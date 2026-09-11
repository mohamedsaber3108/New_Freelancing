from django.contrib import admin
from unfold.admin import ModelAdmin as UnfoldModelAdmin

from .models import (
    Industry,
    Skill,
    SkillAlias,
    SkillCluster,
    SkillRelationship,
    Technology,
)


@admin.register(Skill)
class SkillAdmin(UnfoldModelAdmin):
    list_display = ["name", "key", "category", "cluster", "is_emerging"]
    list_filter = ["category", "is_emerging"]
    search_fields = ["name", "key"]


@admin.register(SkillCluster)
class SkillClusterAdmin(UnfoldModelAdmin):
    list_display = ["label", "key"]
    search_fields = ["label", "key"]


@admin.register(SkillAlias)
class SkillAliasAdmin(UnfoldModelAdmin):
    list_display = ["alias", "skill"]
    search_fields = ["alias"]


@admin.register(SkillRelationship)
class SkillRelationshipAdmin(UnfoldModelAdmin):
    list_display = ["from_skill", "kind", "to_skill", "weight"]
    list_filter = ["kind"]


@admin.register(Industry)
class IndustryAdmin(UnfoldModelAdmin):
    list_display = ["name", "key", "regulated"]
    search_fields = ["name"]


@admin.register(Technology)
class TechnologyAdmin(UnfoldModelAdmin):
    list_display = ["name", "key", "category"]
    list_filter = ["category"]
    search_fields = ["name"]
