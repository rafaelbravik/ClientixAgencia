import { nomeDeArquivoLimpo } from "@/lib/messaging/media/nome-de-arquivo";
import type { SupabaseClient } from "@supabase/supabase-js";
import { ingestPrivateMessage } from "../bot/ingest";
import { isUserRef } from "./credentials";

interface PrivateUpdate {
  filename?: string;
  size?: number;
  message_id: number;
  date: number;
  is_private: boolean;
  access_hash: string | null;
  from: { id: string; first_name: string; last_name: string | null; username: string | null };
  peer_id: string;
  text: string | null;
  media_type: string | null;
  media_url: string | null;
  media_mime: string | null;
}
export async function ingestTelegramUserInbound(
  admin: SupabaseClient,
  input: {
    organizationId: string;
    channelSessionId: string;
    account: string;
    payload: PrivateUpdate;
  },
) {
  const p = input.payload;
  if (
    !isUserRef(input.account) ||
    !p.is_private ||
    p.peer_id !== p.from.id ||
    p.peer_id === "777000" ||
    !/^\d+$/.test(p.peer_id) ||
    !p.access_hash ||
    !/^-?\d+$/.test(p.access_hash) ||
    (!p.text && !p.media_url)
  )
    return { status: "ignored" } as const;
  const { data, error } = await admin
    .from("channel_sessions")
    .select("id")
    .eq("organization_id", input.organizationId)
    .eq("id", input.channelSessionId)
    .eq("provider", "telegram")
    .eq("telegram_bot_id", input.account)
    .is("archived_at", null)
    .maybeSingle();
  if (error) return { status: "failed" } as const;
  if (!data) return { status: "ignored" } as const;
  const result = await ingestPrivateMessage(admin, input, input.account, {
    chatId: `tgu:${p.peer_id}:${p.access_hash}`,
    userId: p.from.id,
    externalId: `tgu:${input.account}:${p.peer_id}:${p.message_id}`,
    sentAt: new Date(p.date * 1000).toISOString(),
    text: p.text ?? "",
    displayName: [p.from.first_name, p.from.last_name].filter(Boolean).join(" ") || p.from.username,
    ...(p.media_url && p.media_type
      ? {
          media: {
            type: p.media_type,
            url: p.media_url,
            mime: p.media_mime,
            filename: nomeDeArquivoLimpo(p.filename),
            size: p.size,
          },
        }
      : {}),
  });
  if (result.messageId && p.media_url) {
    const { error: failure } = await admin.rpc("emit_event", {
      p_event_type: "media.persist_requested",
      p_entity_kind: "message",
      p_entity_id: result.messageId,
      p_payload: { message_id: result.messageId, conversation_id: result.conversationId },
      p_metadata: { source: "telegram_user_mtproto" },
      p_organization_id: input.organizationId,
    });
    if (failure) throw new Error("telegram_media_persistence_failed");
  }
  return result;
}
