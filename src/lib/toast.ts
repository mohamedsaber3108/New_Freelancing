/**
 * Use this instead of importing `toast` from "sonner". Loading this module (with the screen that
 * imports it) tells the root to mount the toast container, so pages that never show a toast do
 * not download sonner (spec 14 task 7). sonner replays toasts created before the container
 * subscribed, so a toast raised while it loads is still shown.
 */
import { toast } from "sonner";

import { requestToaster } from "@/components/ui/toaster-signal";

requestToaster();

export { toast };
