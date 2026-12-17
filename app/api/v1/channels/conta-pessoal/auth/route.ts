import { randomUUID } from "node:crypto";
import { requireRole } from "@/lib/auth/require-role";
import { createAdminClient } from "@/lib/supabase/admin";
import { moduloLigado } from "@/lib/instalacao/modulos";
import { fail } from "@/lib/api/wrappers";
import { requireSupportWrite } from "@/lib/impersonate/support";
import { authenticateAccount, inputSchema } from "@/lib/channels/telegram-user/account";
export async function POST(req: Request) {
  const denied = await requireSupportWrite();
  if (denied) return denied;
  const requestId = randomUUID();
  const auth = await requireRole("admin", { requestId, resource: "channels_bot" });
  if (!auth.ok) return auth.response;
  const db = createAdminClient();
  if (!(await moduloLigado(db, "canal_bot")))
    return fail("not_found", "Not found", 404, { requestId });
  const parsed = inputSchema.safeParse(await req.json().catch(() => null));
  if (!parsed.success)
    return fail("invalid_request", "Confira o telefone, o código ou a senha.", 422, { requestId });
  return authenticateAccount(db, auth.org.orgId, auth.user.id, requestId, parsed.data);
}
