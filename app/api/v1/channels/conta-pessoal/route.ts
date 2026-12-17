import { randomUUID } from "node:crypto";
import { requireRole } from "@/lib/auth/require-role";
import { createAdminClient } from "@/lib/supabase/admin";
import { moduloLigado } from "@/lib/instalacao/modulos";
import { fail } from "@/lib/api/wrappers";
import { listAccounts } from "@/lib/channels/telegram-user/account";
export async function GET() {
  const requestId = randomUUID();
  const auth = await requireRole("admin", { requestId, resource: "channels_bot" });
  if (!auth.ok) return auth.response;
  const db = createAdminClient();
  if (!(await moduloLigado(db, "canal_bot")))
    return fail("not_found", "Not found", 404, { requestId });
  return listAccounts(db, auth.org.orgId, requestId);
}
