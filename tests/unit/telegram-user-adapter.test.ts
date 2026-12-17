import { describe, it, expect } from "vitest";
import { telegramUserAdapter } from "@/lib/channels/adapters/telegram-user";
import { createFloodError } from "@/lib/channels/telegram-user/client";

describe("Canal Telegram Usuário (MTProto) - Adapter e Capabilities", () => {
  it("endereça somente conversas privadas com peer MTProto completo", () => {
    expect(
      telegramUserAdapter.resolveRecipient({
        isGroup: false,
        groupChatId: null,
        phoneNumber: null,
        waIdentity: "telegram:user:99887766",
        providerConversationId: "tgu:99887766:123456",
      }),
    ).toBe("tgu:99887766:123456");

    expect(
      telegramUserAdapter.resolveRecipient({
        isGroup: false,
        groupChatId: null,
        phoneNumber: "+5511999998888",
        waIdentity: null,
        providerConversationId: null,
      }),
    ).toBeNull();

    expect(
      telegramUserAdapter.resolveRecipient({
        isGroup: true,
        groupChatId: "-10099887766",
        phoneNumber: null,
        waIdentity: null,
        providerConversationId: "tgu:99887766:123456",
      }),
    ).toBeNull();

    expect(
      telegramUserAdapter.resolveRecipient({
        isGroup: false,
        groupChatId: null,
        phoneNumber: null,
        waIdentity: null,
        providerConversationId: null,
      }),
    ).toBeNull();
  });

  it("deve estruturar erro de flood com código e tempo de espera", () => {
    const err = createFloodError(42);
    expect(err.code).toBe("FLOOD_WAIT");
    expect(err.retryAfterSeconds).toBe(42);
    expect(err.message).toContain("42 segundos");
  });
});
