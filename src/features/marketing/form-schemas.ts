/**
 * Form schemas for the public contact and consultation pages. They live outside the route files so
 * zod stays out of the main bundle: a route file's top-level statements ship with every page, while
 * a module only the page component imports loads with that page.
 */
import { z } from "zod";

export const contactSchema = z.object({
  name: z.string().min(2, "Tell us who you are"),
  email: z.string().email("Enter a valid email"),
  company: z.string().optional(),
  message: z.string().min(10, "A little more detail helps us route this"),
});
export type ContactValues = z.infer<typeof contactSchema>;

export const consultationSchema = z.object({
  name: z.string().min(2, "Tell us who you are"),
  email: z.string().email("Enter a valid email"),
  problem: z.string().min(20, "Describe the problem in at least 20 characters"),
});
export type ConsultationValues = z.infer<typeof consultationSchema>;
