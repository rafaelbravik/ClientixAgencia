import { randomBytes, randomUUID } from "node:crypto";
import { Redis } from "@upstash/redis";
import { z } from "zod";
import type { SupabaseClient } from "@supabase/supabase-js";
import { env } from "@/lib/env";
import { audit } from "@/lib/audit";
import { ok, fail } from "@/lib/api/wrappers";
import { encryptWebhookSecret, decryptWebhookSecret } from "@/lib/webhooks/secrets";
import { getTelegramAppCredentials } from "./app-credentials";
import { mensagemErroTelegram } from "./auth-errors";
import { telegramUserCheckPassword, telegramUserSendCode, telegramUserSignIn } from "./client";

export const inputSchema = z.discriminatedUnion("action", [
  z
    .object({
      action: z.literal("send_code"),
      phone: z
        .string()
        .trim()
        .regex(/^\+[1-9]\d{7,14}$/),
    })
    .strict(),
  z
    .object({
      action: z.literal("sign_in"),
      challenge: z.string().uuid(),
      code: z.string().regex(/^\d{4,8}$/),
    })
    .strict(),
  z
    .object({
      action: z.literal("check_password"),
      challenge: z.string().uuid(),
      password: z.string().min(1).max(256),
    })
    .strict(),
]);
type Input = z.infer<typeof inputSchema>;
interface Challenge {
  phone: string;
  sessionString: string;
  phoneCodeHash: string;
  step: "sign_in" | "check_password";
  apiId: number;
}

export async function listAccounts(db: SupabaseClient, org: string, requestId: string) {
  const { data, error } = await db
    .from("channel_sessions")
    .select("id,display_name,status,last_health_check_at")
    .eq("organization_id", org)
    .eq("provider", "telegram")
    .like("telegram_bot_id", "user:%")
    .is("archived_at", null)
    .order("created_at", { ascending: false });
  if (error) return fail("internal_error", "Erro ao consultar contas.", 500, { requestId });
  return ok(
    {
      configured: Boolean(await getTelegramAppCredentials()),
      sessions: data.map((s) => ({
        id: s.id,
        name: s.display_name,
        status:
          Date.now() - Date.parse(s.last_health_check_at || "1970-01-01") > 180000
            ? "FAILED"
            : s.status,
      })),
    },
    { requestId },
  );
}

export async function authenticateAccount(
  db: SupabaseClient,
  org: string,
  user: string,
  requestId: string,
  input: Input,
) {
  const app = await getTelegramAppCredentials();
  if (!app)
    return fail(
      "integration_unavailable",
      "Configure o API ID e o API Hash no painel da instalação.",
      503,
      { requestId },
    );
  const url = env.UPSTASH_REDIS_REST_URL,
    token = env.UPSTASH_REDIS_REST_TOKEN;
  if (!url || !token)
    return fail("integration_unavailable", "Redis indisponível.", 503, { requestId });
  const redis = new Redis({ url, token, retry: false });
  const scope = `mtproto:${org}:${user}:`;
  const expired = () =>
    fail("invalid_state", "A tentativa expirou. Solicite outro código.", 409, { requestId });
  const event = async (id?: string) =>
    audit({
      organizationId: org,
      actorUserId: user,
      action: id ? "channel.connected" : "channel.pairing_code_requested",
      resourceType: "channel_session",
      resourceId: id,
      requestId,
      metadata: { step: input.action },
    });
  async function store(state: Challenge) {
    const encrypted = await encryptWebhookSecret(db, JSON.stringify(state));
    if (!encrypted) throw new Error("encryption_failed");
    const challenge = randomUUID();
    await redis.set(scope + challenge, encrypted, { ex: 300 });
    await event();
    return ok({ challenge, step: state.step }, { requestId });
  }
  try {
    // A sessão MTProto nunca vai para o navegador. A referência opaca é
    // temporária e só pode ser usada pelo mesmo usuário da mesma organização.
    if (input.action === "send_code") {
      if (!(await redis.set(scope + "send", 1, { nx: true, ex: 60 })))
        return fail("rate_limited", "Aguarde um minuto antes de solicitar outro código.", 429, {
          requestId,
        });
      const sent = await telegramUserSendCode({ ...app, phone: input.phone });
      if (sent.emailRequired)
        return fail(
          "invalid_state",
          "A conta exige verificação por e-mail, indisponível neste fluxo.",
          422,
          { requestId },
        );
      return await store({
        apiId: app.apiId,
        phone: input.phone,
        sessionString: sent.sessionString,
        phoneCodeHash: sent.phoneCodeHash,
        step: "sign_in",
      });
    }
    const key = scope + input.challenge;
    const ciphertext = await redis.get<string>(key);
    if (!ciphertext) return expired();
    const text = await decryptWebhookSecret(db, ciphertext);
    if (!text) return expired();
    const state = JSON.parse(text) as Challenge;
    if (state.step !== input.action || state.apiId !== app.apiId) return expired();
    const attempts = await redis.incr(key + ":attempts");
    if (attempts === 1) await redis.expire(key + ":attempts", 310);
    if (attempts > 5) {
      await redis.del(key);
      return expired();
    }
    if (!(await redis.set(key + ":lock", 1, { nx: true, ex: 120 })))
      return fail("invalid_state", "Confirmação em andamento.", 409, { requestId });
    try {
      if ((await redis.get(key)) !== ciphertext) return expired();
      const params = { ...app, phone: state.phone, sessionString: state.sessionString };
      const result =
        input.action === "sign_in"
          ? await telegramUserSignIn({
              ...params,
              phoneCodeHash: state.phoneCodeHash,
              phoneCode: input.code,
            })
          : await telegramUserCheckPassword({ ...params, password: input.password });
      await redis.del(key);
      if (result.passwordNeeded && result.sessionString)
        return await store({
          ...state,
          sessionString: result.sessionString,
          step: "check_password",
        });
      if (
        !result.user ||
        !result.sessionString ||
        !result.success ||
        result.user.phone.replace(/\D/g, "") !== state.phone.slice(1)
      )
        return expired();
      const ref = "user:" + result.user.id;
      const [session, unusedSecret] = await Promise.all([
        encryptWebhookSecret(
          db,
          "mtproto:" +
            JSON.stringify({ org, ref, apiId: app.apiId, sessionString: result.sessionString }),
        ),
        encryptWebhookSecret(db, randomBytes(32).toString("hex")),
      ]);
      if (!session || !unusedSecret) throw new Error("encryption_failed");
      const { data: existing, error: lookup } = await db
        .from("channel_sessions")
        .select("id")
        .eq("organization_id", org)
        .eq("provider", "telegram")
        .eq("telegram_bot_id", ref)
        .is("archived_at", null)
        .maybeSingle();
      if (lookup) throw new Error("lookup_failed");
      const now = new Date().toISOString();
      const fields = {
        display_name:
          [result.user.firstName, result.user.lastName].filter(Boolean).join(" ") +
          " · " +
          state.phone,
        telegram_token_encrypted: session,
        webhook_secret_encrypted: unusedSecret,
        status: "STARTING",
        status_reason: null,
        last_health_check_at: now,
        last_status_change_at: now,
      };
      const query = existing
        ? db
            .from("channel_sessions")
            .update(fields)
            .eq("organization_id", org)
            .eq("id", existing.id)
            .eq("telegram_bot_id", ref)
            .is("archived_at", null)
        : db.from("channel_sessions").insert({
            ...fields,
            provider: "telegram",
            telegram_bot_id: ref,
            organization_id: org,
          });
      const { data, error } = await query.select("id").single();
      if (error?.code === "23505")
        return fail("conflict", "Conta já vinculada a outra conexão.", 409, { requestId });
      if (error?.code === "PT402")
        return fail("plan_limit_reached", "Limite de conexões do plano atingido.", 409, {
          requestId,
        });
      if (error || !data) throw new Error("session_write_failed");
      await event(data.id);
      return ok({ step: "connected", id: data.id }, { requestId });
    } finally {
      await redis.del(key + ":lock").catch(() => undefined);
    }
  } catch (error) {
    const e = mensagemErroTelegram(error);
    return fail(e.code, e.message, e.status, { requestId });
  }
}
