import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Bot, Send, User } from "lucide-react";

import { meta } from "@/components/marketing/page-kit";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { ConfirmAction, FreelancerShell, Section } from "@/features/freelancer/kit";
import { useFreelancerAgent } from "@/hooks/use-freelancer";
import type { AgentMessage } from "@/types/freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/ai-agent")({
  head: () =>
    meta(
      "AI agent — USAM freelancer",
      "A context-aware assistant for opportunities, pricing, proposals, capacity and risks.",
    ),
  component: AgentPage,
});

const prompts = [
  "Which open opportunities fit my availability best?",
  "Is my rate too low for the work I am winning?",
  "Draft a follow-up for the client who went quiet.",
  "What client risks should I watch this month?",
  "Can I take on another project this quarter?",
];

function AgentPage() {
  const tr = useTr();
  const ask = useFreelancerAgent();
  const [messages, setMessages] = useState<AgentMessage[]>([]);
  const [prompt, setPrompt] = useState("");

  const send = (text: string) => {
    const value = text.trim();
    if (!value) return;
    setMessages((current) => [
      ...current,
      { id: `u-${current.length}`, role: "user", content: value, at: new Date().toISOString() },
    ]);
    setPrompt("");
    ask.mutate(
      { prompt: value },
      { onSuccess: (reply) => setMessages((current) => [...current, reply]) },
    );
  };

  return (
    <FreelancerShell
      title={tr("AI agent")}
      description={tr("It knows your pipeline, capacity and rates. Every high-impact action still needs your approval.")}
    >
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
        <div className="space-y-4">
          <Panel className="min-h-64 space-y-4">
            {messages.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                {tr("Ask anything about your work. Nothing is sent to a client without your confirmation.")}
              </p>
            ) : null}

            {messages.map((message) => (
              <div key={message.id} className="flex gap-3">
                <span className="grid size-7 shrink-0 place-items-center rounded-md bg-muted">
                  {message.role === "assistant" ? (
                    <Bot className="size-4 text-primary" aria-hidden />
                  ) : (
                    <User className="size-4 text-muted-foreground" aria-hidden />
                  )}
                </span>
                <div className="space-y-3">
                  <p className="text-sm">{message.content}</p>
                  {message.actions?.length ? (
                    <div className="flex flex-wrap gap-2">
                      {message.actions.map((action) => (
                        <ConfirmAction
                          key={action.id}
                          trigger={
                            <Button size="sm" variant="outline">
                              {tr(action.title)}
                            </Button>
                          }
                          title={tr(action.title)}
                          description={action.rationale}
                          details={[
                            { label: "Type", value: tr(action.kind.replace(/_/g, " ")) },
                            { label: "Impact", value: action.impact },
                          ]}
                          acknowledgement={tr("I have read what this does and I approve it.")}
                          confirmLabel={tr("Approve action")}
                          onConfirm={() => undefined}
                        />
                      ))}
                    </div>
                  ) : null}
                </div>
              </div>
            ))}

            {ask.isPending ? <p className="text-sm text-muted-foreground">{tr("Thinking…")}</p> : null}
            {ask.isError ? (
              <p className="text-sm text-error">
                {tr("The assistant could not answer.")}{" "}
                <Button type="button" variant="link" className="h-auto p-0 align-baseline text-inherit underline" onClick={() => ask.reset()}>
                  {tr("Try again")}
                </Button>
              </p>
            ) : null}
          </Panel>

          <Panel className="space-y-3">
            <Label htmlFor="agent-prompt">{tr("Ask the agent")}</Label>
            <Textarea
              id="agent-prompt"
              rows={3}
              value={prompt}
              placeholder={tr("Should I raise my rate for the next contract?")}
              onChange={(event) => setPrompt(event.target.value)}
            />
            <Button onClick={() => send(prompt)} disabled={ask.isPending || prompt.trim().length === 0}>
              <Send className="size-4" aria-hidden />
              {tr("Send")}
            </Button>
          </Panel>
        </div>

        <Section title={tr("Starting points")}>
          <div className="flex flex-col gap-2">
            {prompts.map((item) => (
              <Button key={item} variant="outline" size="sm" className="h-auto justify-start py-2 text-start" onClick={() => send(tr(item))}>
                {tr(item)}
              </Button>
            ))}
            <Badge variant="outline" className="mt-2 justify-center">
              {tr("Mock responses in this build")}
            </Badge>
          </div>
        </Section>
      </div>
    </FreelancerShell>
  );
}
