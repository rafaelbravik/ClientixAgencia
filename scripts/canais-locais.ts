import { createLogger } from "@/lib/agent-engine/obs/logger";
import { createAdminClient } from "@/lib/supabase/admin";
import { runMessaging } from "@/lib/channels/telegram-user/background";
const stop = new AbortController();
process.once("SIGINT", () => stop.abort());
process.once("SIGTERM", () => stop.abort());
void runMessaging(createAdminClient(), createLogger(), stop.signal);
