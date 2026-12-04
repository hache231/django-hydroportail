from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin

from .models import (
    Operator,
    Product,
    Province,
    Sector,
    Service,
    Station,
    StationType,
    Supplier,
    Territory,
)


class AreaAdmin(GISModelAdmin):
    search_fields = ["name", "code"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(Province)
class ProvinceAdmin(AreaAdmin):
    list_display = ["name", "code"]


@admin.register(Territory)
class TerritoryAdmin(AreaAdmin):
    list_display = ["name", "code", "province"]
    list_filter = ["province"]
    list_select_related = ["province"]
    autocomplete_fields = ["province"]


@admin.register(Sector)
class SectorAdmin(AreaAdmin):
    list_display = ["name", "code", "territory", "province"]
    list_filter = ["territory__province"]
    list_select_related = ["territory__province"]
    autocomplete_fields = ["territory"]

    @admin.display(description="province", ordering="territory__province__name")
    def province(self, obj: Sector):
        return obj.territory.province


@admin.register(Station)
class StationAdmin(GISModelAdmin):
    list_display = ["name", "code", "station_type", "operator", "sector", "status"]
    list_filter = ["station_type", "status", "operator", "sector__territory__province"]
    list_select_related = ["station_type", "operator", "sector"]
    search_fields = ["name", "code", "address"]
    autocomplete_fields = ["sector", "operator"]
    filter_horizontal = ["products", "services", "suppliers"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(StationType, Operator, Product, Service, Supplier)
class ReferenceItemAdmin(admin.ModelAdmin):
    search_fields = ["name"]
