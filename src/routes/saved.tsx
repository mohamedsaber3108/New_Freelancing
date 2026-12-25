import { useState } from "react";
import { createFileRoute, Link } from "@tanstack/react-router";
import { Bookmark, FolderPlus, Trash2 } from "lucide-react";

import { Container, CTABanner, Section, meta } from "@/components/marketing/page-kit";
import { EmptyState } from "@/components/states/state-views";
import { Panel, Text } from "@/design-system/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { PublicShell } from "@/layouts/public-shell";
import { DEFAULT_COLLECTION, useDiscoveryStore } from "@/stores/discovery-store";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/saved")({
  head: () =>
    meta(
      "Saved — your shortlists of talent, services, solutions and teams",
      "Everything you saved while exploring, organised into collections you can compare, revisit and turn into a brief.",
    ),
  component: SavedPage,
});

function SavedPage() {
  const tr = useTr();
  const saved = useDiscoveryStore((s) => s.saved);
  const collections = useDiscoveryStore((s) => s.collections);
  const removeSaved = useDiscoveryStore((s) => s.removeSaved);
  const moveToCollection = useDiscoveryStore((s) => s.moveToCollection);
  const createCollection = useDiscoveryStore((s) => s.createCollection);
  const [newCollection, setNewCollection] = useState("");

  return (
    <PublicShell>
      <Section>
        <Container>
          <div className="mb-8 max-w-2xl space-y-2">
            <Badge variant="secondary" className="gap-1">
              <Bookmark className="size-3" aria-hidden />
              {tr("Saved")}
            </Badge>
            <h1 className="text-3xl font-semibold tracking-[-0.02em] sm:text-4xl">
              {tr("Your shortlists")}
            </h1>
            <Text className="text-muted-foreground">
              {tr("Group what you saved into collections, then compare them or turn a collection straight into a brief.")}
            </Text>
          </div>

          <form
            className="mb-8 flex max-w-md gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              createCollection(newCollection);
              setNewCollection("");
            }}
          >
            <Input
              value={newCollection}
              onChange={(event) => setNewCollection(event.target.value)}
              placeholder={tr("New collection name")}
              aria-label={tr("New collection name")}
            />
            <Button type="submit" variant="outline">
              <FolderPlus className="size-4" aria-hidden />
              {tr("Create")}
            </Button>
          </form>

          {saved.length === 0 ? (
            <EmptyState
              title={tr("Nothing saved yet")}
              body={tr("Save talent, services, solutions and teams while you explore and they collect here.")}
              action={
                <Button asChild>
                  <Link to="/search">{tr("Start exploring")}</Link>
                </Button>
              }
            />
          ) : (
            <div className="space-y-8">
              {collections
                .filter((collection) => saved.some((item) => item.collection === collection))
                .concat(
                  saved.some((item) => !collections.includes(item.collection))
                    ? [DEFAULT_COLLECTION]
                    : [],
                )
                .filter((value, index, arr) => arr.indexOf(value) === index)
                .map((collection) => {
                  const items = saved.filter((item) => item.collection === collection);
                  return (
                    <div key={collection} className="space-y-3">
                      <div className="flex items-center gap-2">
                        <h2 className="text-lg font-semibold">{collection}</h2>
                        <Badge variant="secondary">{items.length}</Badge>
                      </div>
                      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
                        {items.map((item) => (
                          <Panel key={item.id} className="space-y-3 p-4">
                            <div>
                              <Badge variant="outline" className="mb-2 text-[11px] capitalize">
                                {tr(item.kind)}
                              </Badge>
                              <p className="font-medium">{tr(item.title)}</p>
                              <p className="line-clamp-2 text-sm text-muted-foreground">
                                {tr(item.subtitle)}
                              </p>
                            </div>
                            <div className="flex items-center gap-2">
                              <Select
                                value={item.collection}
                                onValueChange={(value) => moveToCollection(item.id, value)}
                              >
                                <SelectTrigger
                                  className="h-9 flex-1"
                                  aria-label={`${tr("Move")} ${item.title} ${tr("to a collection")}`}
                                >
                                  <SelectValue />
                                </SelectTrigger>
                                <SelectContent>
                                  {collections.map((option) => (
                                    <SelectItem key={option} value={option}>
                                      {tr(option)}
                                    </SelectItem>
                                  ))}
                                </SelectContent>
                              </Select>
                              <Button
                                size="icon"
                                variant="ghost"
                                aria-label={`${tr("Remove")} ${item.title}`}
                                onClick={() => removeSaved(item.id)}
                              >
                                <Trash2 className="size-4" aria-hidden />
                              </Button>
                            </div>
                          </Panel>
                        ))}
                      </div>
                    </div>
                  );
                })}
            </div>
          )}
        </Container>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
