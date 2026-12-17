import { expect, it, vi, beforeEach } from "vitest";
import { authenticateAccount, inputSchema } from "./account";
import { ingestTelegramUserInbound } from "./ingest";
import { telegramCredsForBotId } from "../bot/credentials";
import { resolveTelegramUserCreds } from "./credentials";
const f = vi.hoisted(() => ({
  data: new Map<string, unknown>(),
  send: vi.fn(),
  sign: vi.fn(),
  password: vi.fn(),
  audit: vi.fn(),
  ingest: vi.fn(),
}));
vi.mock("@/lib/env", () => ({
  env: { UPSTASH_REDIS_REST_URL: "https://example.invalid", UPSTASH_REDIS_REST_TOKEN: "test" },
}));
vi.mock("@/lib/audit", () => ({ audit: f.audit }));
vi.mock("@/lib/api/wrappers", () => ({
  ok: (data: unknown) => ({ status: 200, data }),
  fail: (code: string, message: string, status: number) => ({ code, message, status }),
}));
vi.mock("./app-credentials", () => ({
  getTelegramAppCredentials: async () => ({ apiId: 1, apiHash: "hash" }),
}));
vi.mock("./client", () => ({
  telegramUserSendCode: f.send,
  telegramUserSignIn: f.sign,
  telegramUserCheckPassword: f.password,
}));
vi.mock("../bot/ingest", () => ({ ingestPrivateMessage: f.ingest }));
vi.mock("@/lib/webhooks/secrets", () => ({
  encryptWebhookSecret: async (_: unknown, value: string) => Buffer.from(value).toString("hex"),
  decryptWebhookSecret: async (_: unknown, value: string) => Buffer.from(value, "hex").toString(),
}));
vi.mock("@upstash/redis", () => ({
  Redis: class {
    async get(key: string) {
      return f.data.get(key);
    }
    async set(key: string, value: unknown, opts: { nx?: boolean }) {
      if (opts.nx && f.data.has(key)) return null;
      f.data.set(key, value);
      return "OK";
    }
    async del(key: string) {
      f.data.delete(key);
    }
    async incr(key: string) {
      const n = Number(f.data.get(key) ?? 0) + 1;
      f.data.set(key, n);
      return n;
    }
    async expire() {
      return true;
    }
  },
}));
const phone = "+5511999998888";
const db = {
  from: vi.fn().mockReturnThis(),
  select: vi.fn().mockReturnThis(),
  eq: vi.fn().mockReturnThis(),
  is: vi.fn().mockReturnThis(),
  maybeSingle: vi.fn(),
  insert: vi.fn().mockReturnThis(),
  single: vi.fn(),
};
beforeEach(() => {
  vi.clearAllMocks();
  f.data.clear();
  f.send.mockResolvedValue({ sessionString: "privateSession", phoneCodeHash: "privateHash" });
  db.maybeSingle.mockResolvedValue({ data: null });
  db.single.mockResolvedValue({ data: { id: "s" } });
});
async function login(input: unknown, org = "a", user = "u") {
  return (await authenticateAccount(
    db as never,
    org,
    user,
    "req",
    inputSchema.parse(input),
  )) as unknown as { status: number; data: { challenge: string; step: string } };
}
it("vincula o desafio ao usuário e à empresa, sem sessão na resposta, e consome cada etapa só uma vez", async () => {
  const first = await login({ action: "send_code", phone });
  expect(first.data.step).toBe("sign_in");
  expect(JSON.stringify(first)).not.toContain("private");
  expect((await login({ action: "send_code", phone })).status).toBe(429);
  const verify = { action: "sign_in", challenge: first.data.challenge, code: "12345" };
  expect((await login(verify, "b")).status).toBe(409);
  expect((await login(verify, "a", "outro")).status).toBe(409);
  expect(f.sign).not.toHaveBeenCalled();
  f.sign.mockResolvedValue({ passwordNeeded: true, sessionString: "private2" });
  const next = await login(verify);
  expect(next.data.step).toBe("check_password");
  expect((await login(verify)).status).toBe(409);
  expect(db.insert).not.toHaveBeenCalled();
  f.password.mockResolvedValue({
    success: true,
    sessionString: "private3",
    user: { id: "123", phone: phone.slice(1), firstName: "Teste" },
  });
  const confirm = {
    action: "check_password",
    challenge: next.data.challenge,
    password: "passwordTest",
  };
  expect((await login(confirm)).data.step).toBe("connected");
  expect((await login(confirm)).status).toBe(409);
  expect(db.insert).toHaveBeenCalledWith(
    expect.objectContaining({
      organization_id: "a",
      provider: "telegram",
      telegram_bot_id: "user:123",
      status: "STARTING",
    }),
  );
  expect(JSON.stringify(db.insert.mock.calls)).not.toContain("private3");
  expect(JSON.stringify(f.audit.mock.calls)).not.toContain("passwordTest");
});
it("recusa sessão fornecida pelo navegador e telefone sem DDI", () => {
  expect(inputSchema.safeParse({ action: "send_code", phone, session_string: "x" }).success).toBe(
    false,
  );
  expect(inputSchema.safeParse({ action: "send_code", phone: "1234" }).success).toBe(false);
});
it("não usa o token do robô para autenticar uma pessoa ou vice-versa", async () => {
  expect(
    await telegramCredsForBotId(db as never, { organizationId: "a", botId: "user:123" }),
  ).toBeNull();
  expect(
    await resolveTelegramUserCreds(db as never, { organizationId: "a", userId: "123" }),
  ).toBeNull();
  expect(db.from).not.toHaveBeenCalled();
});
it("ignora o serviço de códigos e bloqueia a entrada após desconexão", async () => {
  const receive = (id: string) =>
    ingestTelegramUserInbound(db as never, {
      account: "user:42",
      organizationId: "org",
      channelSessionId: "s",
      payload: {
        from: { id, first_name: "A", last_name: null, username: null },
        message_id: 4,
        date: 123,
        is_private: true,
        peer_id: id,
        access_hash: "-22",
        text: "oi",
        media_type: null,
        media_url: null,
        media_mime: null,
      },
    });
  expect((await receive("777000")).status).toBe("ignored");
  expect(db.from).not.toHaveBeenCalled();
  expect((await receive("13")).status).toBe("ignored");
  expect(f.ingest).not.toHaveBeenCalled();
  db.maybeSingle.mockResolvedValue({ data: { id: "s" } });
  f.ingest.mockResolvedValue({ status: "ingested" });
  await receive("13");
  expect(f.ingest).toHaveBeenCalledWith(
    db,
    expect.anything(),
    "user:42",
    expect.objectContaining({ chatId: "tgu:13:-22", externalId: "tgu:user:42:13:4" }),
  );
});

it("não aceita reaproveitar uma sessão cifrada em outra empresa", async () => {
  const encrypted = Buffer.from(
    "mtproto:" +
      JSON.stringify({ org: "a", ref: "user:123", apiId: 1, sessionString: "testSession" }),
  ).toString("hex");
  db.maybeSingle.mockResolvedValue({ data: { id: "s", telegram_token_encrypted: encrypted } });
  const resolve = (org: string) =>
    resolveTelegramUserCreds(db as never, { organizationId: org, userId: "user:123" });
  expect((await resolve("a"))?.sessionString).toBe("testSession");
  expect(await resolve("b")).toBeNull();
});
