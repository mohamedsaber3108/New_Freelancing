"""
Skill ontology + Industry + Technology graphs (Talent domain, blueprint §47, spec 07).

Skills are NOT free-text strings: a normalized `Skill` has aliases, a cluster, and typed
relationships (parent/related/prerequisite/substitute). Industries and Technologies are
first-class graph nodes linked to skills. This underpins matching (M4) and evidence-weighted
confidence (SkillClaim/SkillEvidence live on the provider in apps.talent).
"""
from __future__ import annotations

from django.db import models

from apps.core.models import BaseModel, TimeStampedModel


class SkillCluster(BaseModel):
    """A normalized family of equivalent skills (e.g. React / React.js / ReactJS)."""

    key = models.SlugField(max_length=120, unique=True)
    label = models.CharField(max_length=160)

    class Meta:
        db_table = "skill_cluster"

    def __str__(self) -> str:
        return self.label


class Skill(BaseModel):
    key = models.SlugField(max_length=120, unique=True)
    name = models.CharField(max_length=160, db_index=True)
    cluster = models.ForeignKey(SkillCluster, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="skills")
    category = models.CharField(max_length=120, blank=True, default="")
    is_emerging = models.BooleanField(default=False)

    class Meta:
        db_table = "skill"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class SkillAlias(TimeStampedModel):
    """Synonyms/variants that normalize to a canonical skill."""

    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="aliases")
    alias = models.CharField(max_length=160, db_index=True)

    class Meta:
        db_table = "skill_alias"
        constraints = [models.UniqueConstraint(fields=["alias"], name="uq_skill_alias")]


class SkillRelationKind(models.TextChoices):
    PARENT = "parent", "Parent"
    CHILD = "child", "Child"
    RELATED = "related", "Related"
    PREREQUISITE = "prerequisite", "Prerequisite"
    SUBSTITUTE = "substitute", "Substitute"
    USED_WITH = "used_with", "Used with"


class SkillRelationship(TimeStampedModel):
    from_skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="relations_from")
    to_skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="relations_to")
    kind = models.CharField(max_length=16, choices=SkillRelationKind.choices)
    weight = models.FloatField(default=1.0)

    class Meta:
        db_table = "skill_relationship"
        constraints = [
            models.UniqueConstraint(fields=["from_skill", "to_skill", "kind"],
                                    name="uq_skill_relationship"),
        ]


class Industry(BaseModel):
    key = models.SlugField(max_length=120, unique=True)
    name = models.CharField(max_length=160, db_index=True)
    regulated = models.BooleanField(default=False)

    class Meta:
        db_table = "industry"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Technology(BaseModel):
    key = models.SlugField(max_length=120, unique=True)
    name = models.CharField(max_length=160, db_index=True)
    category = models.CharField(max_length=120, blank=True, default="")  # language/framework/cloud/db/ai/tool
    skills = models.ManyToManyField(Skill, blank=True, related_name="technologies")

    class Meta:
        db_table = "technology"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


def normalize_skill(raw: str) -> Skill | None:
    """Resolve a free-text skill string to a canonical Skill via name or alias."""
    if not raw:
        return None
    needle = raw.strip()
    skill = Skill.objects.filter(name__iexact=needle).first()
    if skill:
        return skill
    alias = SkillAlias.objects.filter(alias__iexact=needle).select_related("skill").first()
    return alias.skill if alias else None
