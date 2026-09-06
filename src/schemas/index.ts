import { z } from "zod";

export const signInSchema = z.object({
  email: z.string().min(1, "Email is required").email("Enter a valid email"),
  password: z.string().min(8, "Use at least 8 characters"),
  remember: z.boolean().optional(),
});
export type SignInValues = z.infer<typeof signInSchema>;

export const problemIntakeSchema = z.object({
  problem: z.string().min(24, "Describe the problem in at least 24 characters"),
  outcome: z.string().min(6, "What does success look like?"),
  budget: z.coerce.number().min(100, "Minimum budget is 100"),
  urgency: z.enum(["exploring", "this_quarter", "urgent"]),
});
export type ProblemIntakeValues = z.infer<typeof problemIntakeSchema>;

export const profileSchema = z.object({
  name: z.string().min(2, "Name is required"),
  headline: z.string().max(120, "Keep it under 120 characters"),
  locale: z.enum(["en", "ar"]),
});
export type ProfileValues = z.infer<typeof profileSchema>;

/** Maps a Django-style field error map onto react-hook-form. */
export function applyServerErrors<T extends Record<string, unknown>>(
  errors: Record<string, string[]> | null,
  setError: (field: keyof T & string, error: { type: string; message: string }) => void,
) {
  if (!errors) return;
  for (const [field, messages] of Object.entries(errors)) {
    setError(field as keyof T & string, { type: "server", message: messages[0] ?? "Invalid value" });
  }
}
