/** Members, roles, permissions and invitations for Business and Enterprise workspaces. */
import { useState } from "react";

import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Panel, Text } from "@/design-system/primitives";
import { ConfirmAction, DataTable, KeyValue, OrgShell, Section } from "@/features/org/kit";
import { useInviteMember, useOrgDirectory, useOrgMembers } from "@/hooks/use-org";
import type { OrgMember, OrgPersona } from "@/types/org";
import { useTr } from "@/i18n/provider";

const ROLES: OrgMember["role"][] = ["owner", "admin", "manager", "member", "viewer", "finance", "procurement"];

export function MembersView({ persona }: { persona: OrgPersona }) {
  const tr = useTr();
  const members = useOrgMembers();
  const directory = useOrgDirectory();
  const invite = useInviteMember();

  const [form, setForm] = useState({ name: "", email: "", role: "member" as OrgMember["role"], department: "", team: "" });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [receipt, setReceipt] = useState<string | null>(null);

  const validate = () => {
    const next: Record<string, string> = {};
    if (form.name.trim().length < 2) next['name'] = "Enter the person's full name.";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) next['email'] = "Enter a valid work email address.";
    if (!form.department.trim()) next['department'] = "Choose a department.";
    if (!form.team.trim()) next['team'] = "Choose a team.";
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const submit = () => {
    if (!validate()) return;
    invite.mutate(form, {
      onSuccess: (member) => {
        setReceipt(`${member.name} invited as ${member.role}. They must accept the invitation before gaining access.`);
        setForm({ name: "", email: "", role: "member", department: "", team: "" });
      },
    });
  };

  return (
    <OrgShell persona={persona} title={tr("Members and roles")} description={tr("Who has access, what they can do, and who invited them.")}>
      <div className="space-y-8">
        {receipt ? (
          <Panel variant="muted" className="text-sm">
            {receipt}
          </Panel>
        ) : null}

        <Section title={tr("Organisation structure")}>
          <AsyncState query={directory} skeleton={<CardSkeleton rows={3} />}>
            {(data) => (
              <Panel className="space-y-3">
                <KeyValue
                  items={[
                    { label: "Departments", value: data.departments.join(", ") },
                    { label: "Teams", value: data.teams.join(", ") },
                  ]}
                />
                <div className="flex flex-wrap gap-2">
                  {data.workspaces.map((workspace) => (
                    <Badge key={workspace.id} variant="secondary">
                      {workspace.name} · {workspace.plan}
                    </Badge>
                  ))}
                </div>
              </Panel>
            )}
          </AsyncState>
        </Section>

        <Section title={tr("Members")} description={tr("Roles decide what each person can approve, spend and see.")}>
          <AsyncState query={members} skeleton={<CardSkeleton rows={5} />}>
            {(data) => (
              <div className="space-y-4">
                <DataTable
                  columns={["Name", "Email", "Role", "Department", "Team"]}
                  rows={data.results.map((member) => ({
                    id: member.id,
                    cells: [member.name, member.email, member.role, member.department, member.team],
                    status: member.status,
                  }))}
                />
                <div className="grid gap-3 md:grid-cols-2">
                  {data.results.map((member) => (
                    <Panel key={`${member.id}-perms`} className="space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <p className="font-medium">{member.name}</p>
                        <Badge variant="secondary">{tr(member.role)}</Badge>
                      </div>
                      <Text token="label">{tr("Permissions")}</Text>
                      <div className="flex flex-wrap gap-1">
                        {member.permissions.map((permission) => (
                          <Badge key={permission} variant="outline">
                            {tr(permission)}
                          </Badge>
                        ))}
                      </div>
                      {member.role !== "owner" ? (
                        <ConfirmAction
                          trigger={
                            <Button size="sm" variant="outline">
                              {tr("Revoke access")}
                            </Button>
                          }
                          title={`${tr("Revoke access for")} ${member.name}`}
                          description={tr("They lose access to every workspace, project and document immediately.")}
                          acknowledgement={`${tr("I want to remove")} ${member.name}'${tr("s access.")}`}
                          confirmLabel={tr("Revoke access")}
                          onConfirm={() => setReceipt(`${member.name}'s access was revoked.`)}
                        />
                      ) : null}
                    </Panel>
                  ))}
                </div>
              </div>
            )}
          </AsyncState>
        </Section>

        <Section title={tr("Invite a member")}>
          <Panel className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-1">
                <Label htmlFor="member-name">{tr("Full name")}</Label>
                <Input
                  id="member-name"
                  value={form.name}
                  onChange={(event) => setForm((prev) => ({ ...prev, name: event.target.value }))}
                  aria-invalid={Boolean(errors['name'])}
                />
                {errors['name'] ? <p className="text-xs text-destructive">{errors['name']}</p> : null}
              </div>
              <div className="space-y-1">
                <Label htmlFor="member-email">{tr("Work email")}</Label>
                <Input
                  id="member-email"
                  type="email"
                  value={form.email}
                  onChange={(event) => setForm((prev) => ({ ...prev, email: event.target.value }))}
                  aria-invalid={Boolean(errors['email'])}
                />
                {errors['email'] ? <p className="text-xs text-destructive">{errors['email']}</p> : null}
              </div>
              <div className="space-y-1">
                <Label htmlFor="member-department">{tr("Department")}</Label>
                <Input
                  id="member-department"
                  value={form.department}
                  onChange={(event) => setForm((prev) => ({ ...prev, department: event.target.value }))}
                  aria-invalid={Boolean(errors['department'])}
                />
                {errors['department'] ? <p className="text-xs text-destructive">{errors['department']}</p> : null}
              </div>
              <div className="space-y-1">
                <Label htmlFor="member-team">{tr("Team")}</Label>
                <Input
                  id="member-team"
                  value={form.team}
                  onChange={(event) => setForm((prev) => ({ ...prev, team: event.target.value }))}
                  aria-invalid={Boolean(errors['team'])}
                />
                {errors['team'] ? <p className="text-xs text-destructive">{errors['team']}</p> : null}
              </div>
            </div>
            <div className="space-y-1">
              <Text token="label">{tr("Role")}</Text>
              <div className="flex flex-wrap gap-2">
                {ROLES.map((role) => (
                  <Button
                    key={role}
                    type="button"
                    size="sm"
                    variant={form.role === role ? "default" : "outline"}
                    onClick={() => setForm((prev) => ({ ...prev, role }))}
                    aria-pressed={form.role === role}
                  >
                    {tr(role)}
                  </Button>
                ))}
              </div>
            </div>
            {invite.isError ? (
              <p className="text-sm text-destructive">
                {tr("We could not send that invitation. Check the details and try again.")}
              </p>
            ) : null}
            <ConfirmAction
              trigger={<Button type="button">{tr("Send invitation")}</Button>}
              title={tr("Send this invitation")}
              description={tr("The person receives access to your workspace with the role you selected.")}
              details={[
                { label: "Name", value: form.name || "—" },
                { label: "Email", value: form.email || "—" },
                { label: "Role", value: form.role },
              ]}
              acknowledgement={tr("I confirm this person should have access at this role.")}
              confirmLabel={tr("Send invitation")}
              pending={invite.isPending}
              onConfirm={submit}
            />
          </Panel>
        </Section>
      </div>
    </OrgShell>
  );
}
