/**
 * Which buttons the client sees on one milestone (Spec 06 req 3, Spec 08, Spec 09). Plain data and
 * functions with no imports besides dispute-form, so a node test can run them.
 */
import { canOpenDispute } from "./dispute-form";

export type ClientMilestoneActions = {
  accept: boolean;
  requestChanges: boolean;
  dispute: boolean;
  releaseWarranty: boolean;
};

export function clientMilestoneActions(state: string | undefined): ClientMilestoneActions {
  return {
    accept: state === "submitted",
    requestChanges: state === "submitted",
    dispute: canOpenDispute(state),
    // The warranty hold exists only after release, so the early-release button waits for "accepted".
    releaseWarranty: state === "accepted",
  };
}
