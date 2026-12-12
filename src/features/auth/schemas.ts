import { z } from "zod";

const email = z.string().trim().min(1, "Email is required").email("Enter a valid email").max(255);
const password = z
  .string()
  .min(10, "Use at least 10 characters")
  .max(128, "Password is too long")
  .regex(/[a-z]/, "Include a lowercase letter")
  .regex(/[A-Z]/, "Include an uppercase letter")
  .regex(/[0-9]/, "Include a number");

export const loginSchema = z.object({
  email,
  password: z.string().min(1, "Password is required").max(128),
  remember: z.boolean(),
  /** Staff only: the 6-digit code or a recovery code, asked for after the server requests it. */
  otp: z.string().trim().max(32).optional(),
});
export type LoginValues = z.infer<typeof loginSchema>;

export const registerSchema = z
  .object({
    firstName: z.string().trim().min(1, "First name is required").max(60),
    lastName: z.string().trim().min(1, "Last name is required").max(60),
    email,
    password,
    country: z.string().min(1, "Select your country"),
    language: z.enum(["en", "ar"]),
    // Mandatory contractual acceptance (must be explicitly checked — never pre-checked).
    acceptTerms: z.literal(true, { message: "You must accept the terms to continue" }),
    // Optional marketing opt-in — separate from Terms, never blocks registration, default off.
    acceptMarketing: z.boolean(),
  })
  .strict();
export type RegisterValues = z.infer<typeof registerSchema>;

export const forgotPasswordSchema = z.object({ email });
export type ForgotPasswordValues = z.infer<typeof forgotPasswordSchema>;

export const resetPasswordSchema = z
  .object({ password, confirmPassword: z.string() })
  .refine((v) => v.password === v.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });
export type ResetPasswordValues = z.infer<typeof resetPasswordSchema>;

export const changePasswordSchema = z
  .object({
    currentPassword: z.string().min(1, "Enter your current password"),
    password,
    confirmPassword: z.string(),
  })
  .refine((v) => v.password === v.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });
export type ChangePasswordValues = z.infer<typeof changePasswordSchema>;

/** Rough strength signal used for the meter — never a validation gate. */
export function passwordStrength(value: string): { score: 0 | 1 | 2 | 3 | 4; label: string } {
  let score = 0;
  if (value.length >= 10) score += 1;
  if (/[a-z]/.test(value) && /[A-Z]/.test(value)) score += 1;
  if (/[0-9]/.test(value)) score += 1;
  if (/[^A-Za-z0-9]/.test(value) && value.length >= 14) score += 1;
  const labels = ["Too short", "Weak", "Fair", "Strong", "Excellent"] as const;
  return { score: score as 0 | 1 | 2 | 3 | 4, label: labels[score]! };
}

export const countries = [
  "Egypt",
  "Saudi Arabia",
  "United Arab Emirates",
  "Jordan",
  "Morocco",
  "United Kingdom",
  "United States",
  "Germany",
  "Other",
];
