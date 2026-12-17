import { expect, it, vi } from "vitest";

const f = vi.hoisted(() => ({
  credentials: vi.fn(),
  sendMessage: vi.fn(),
  sendMedia: vi.fn(),
}));

vi.mock("@/lib/supabase/admin", () => ({ createAdminClient: () => ({}) }));
vi.mock("@/lib/channels/telegram-user/credentials", () => ({
  resolveTelegramUserCreds: f.credentials,
}));
vi.mock("@/lib/channels/telegram-user/client", () => ({
  telegramUserEditMessage: vi.fn(),
  telegramUserFetchMedia: vi.fn(),
  telegramUserGetMe: vi.fn(),
  telegramUserRevokeMessage: vi.fn(),
  telegramUserSendMessage: f.sendMessage,
  telegramUserSendMedia: f.sendMedia,
}));

import { telegramUserAdapter } from "@/lib/channels/adapters/telegram-user";

it("envia vídeo com legenda como mídia, sem substituir pelo texto", async () => {
  const credentials = {
    apiId: 1,
    apiHash: "hash",
    sessionString: "session",
    channelSessionId: "session-id",
    userId: "123",
    phone: "",
  };
  f.credentials.mockResolvedValue(credentials);
  f.sendMedia.mockResolvedValue({ messageId: "101", date: 123 });

  const result = await telegramUserAdapter.send({
    organizationId: "org-1",
    sessionRef: "user:123",
    providerConversationId: "tgu:456:789",
    to: "tgu:456:789",
    kind: "video",
    body: "legenda do vídeo",
    media: {
      url: "https://storage.example/video.mp4",
      mime: "video/mp4",
      filename: "video.mp4",
      caption: "legenda do vídeo",
    },
  } as never);

  expect(result.externalId).toBe("tgu:456:789:101");
  expect(f.sendMedia).toHaveBeenCalledWith(
    credentials,
    expect.objectContaining({
      to: "tgu:456:789",
      mediaType: "video",
      caption: "legenda do vídeo",
    }),
  );
  expect(f.sendMessage).not.toHaveBeenCalled();
});
