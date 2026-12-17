import { setTimeout as delay } from "node:timers/promises";
import type { SupabaseClient } from "@supabase/supabase-js";
import type { Logger } from "@/lib/agent-engine/obs/logger";
import { telegramCredsForBotId, telegramRequest } from "../bot/credentials";
import { ingestTelegramInbound } from "../bot/ingest";
import { runTelegramUserListenerLoop } from "./listener";

// Apenas conexões criadas em localhost, sem webhook. Confirma o lote
// pelo offset só depois de persistir. A chave externa absorve reentregas.
export async function pollLocalBots(db: SupabaseClient, log: Logger, signal: AbortSignal) {
  const offsets = new Map<string, number>();
  while (!signal.aborted) {
    let wait = 10000;
    try {
      const { data, error } = await db
        .from("channel_sessions")
        .select("id,organization_id,telegram_bot_id,webhook_path_token")
        .eq("provider", "telegram")
        .like("webhook_path_token", "poll\\_%")
        .is("archived_at", null)
        .eq("status", "WORKING");
      if (error) throw error;
      const active = new Set(data.map((row) => row.webhook_path_token));
      for (const key of offsets.keys()) if (!active.has(key)) offsets.delete(key);
      await Promise.all(
        data.map(async (row) => {
          const key = row.webhook_path_token;
          if (!key.startsWith("poll_") || !/^\d+$/.test(row.telegram_bot_id)) return;
          try {
            const creds = await telegramCredsForBotId(db, {
              organizationId: row.organization_id,
              botId: row.telegram_bot_id,
            });
            if (!creds) return;
            const updates = await telegramRequest<{ update_id: number }[]>(
              creds.token,
              "getUpdates",
              { timeout: 8, offset: offsets.get(key), allowed_updates: ["message"] },
            );
            for (const payload of updates) {
              if (signal.aborted) break;
              await ingestTelegramInbound(db, {
                organizationId: row.organization_id,
                channelSessionId: row.id,
                payload,
              });
              offsets.set(key, payload.update_id + 1);
            }
            wait = 500;
          } catch {
            log.warn("Falha na leitura local do bot", { channel_session_id: row.id });
          }
        }),
      );
    } catch {
      log.warn("Falha ao consultar bots locais", {});
    }
    await delay(wait, undefined, { signal }).catch(() => undefined);
  }
}
export async function runMessaging(db: SupabaseClient, log: Logger, signal: AbortSignal) {
  await Promise.all([runTelegramUserListenerLoop(db, log, signal), pollLocalBots(db, log, signal)]);
}
