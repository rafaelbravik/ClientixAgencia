import type { SupabaseClient } from "@supabase/supabase-js";
import { decryptWebhookSecret } from "@/lib/webhooks/secrets";
import { getTelegramAppCredentials } from "./app-credentials";

// A referência do bot é sempre numérica. A conta pessoal tem um namespace
// próprio na mesma coluna, inclusive no índice único de conexões ativas.
export function isUserRef(ref: string) {
  return /^user:[1-9]\d*$/.test(ref);
}
export interface TelegramUserCredentials {
  channelSessionId: string;
  userId: string;
  phone: string;
  apiId: number;
  apiHash: string;
  sessionString: string;
}
export async function resolveTelegramUserCreds(
  db: SupabaseClient,
  opts: { organizationId: string; userId: string },
): Promise<TelegramUserCredentials | null> {
  if (!isUserRef(opts.userId)) return null;
  const { data, error } = await db
    .from("channel_sessions")
    .select("id,telegram_token_encrypted")
    .eq("organization_id", opts.organizationId)
    .eq("provider", "telegram")
    .eq("telegram_bot_id", opts.userId)
    .is("archived_at", null)
    .maybeSingle();
  if (error) throw new Error("telegram_user_lookup_failed");
  if (!data?.telegram_token_encrypted) return null;
  const app = await getTelegramAppCredentials();
  if (!app) return null;
  const value = await decryptWebhookSecret(db, data.telegram_token_encrypted);
  if (!value?.startsWith("mtproto:")) return null;
  const record = JSON.parse(value.slice(8));
  if (
    record.org !== opts.organizationId ||
    record.ref !== opts.userId ||
    record.apiId !== app.apiId ||
    typeof record.sessionString !== "string"
  )
    return null;
  const sessionString = record.sessionString;
  return sessionString
    ? { ...app, sessionString, channelSessionId: data.id, userId: opts.userId.slice(5), phone: "" }
    : null;
}
