"""Référentiel géographique (province > territoire > secteur) et points de distribution.

Toutes les géométries sont en WGS 84 (SRID 4326). Les clés étrangères vers le référentiel sont
en `PROTECT` : supprimer une province ne doit jamais effacer en cascade ses stations.
"""

from django.contrib.gis.db import models
from django.db.models.functions import Lower

from apps.core.models import TimeStampedModel

SRID = 4326


class AdministrativeArea(TimeStampedModel):
    """Champs communs aux trois niveaux du découpage administratif."""

    code = models.CharField("code", max_length=20, unique=True)
    name = models.CharField("nom", max_length=100)
    boundary = models.MultiPolygonField("limites", srid=SRID)
    centroid = models.PointField("point central", srid=SRID)

    class Meta:
        abstract = True
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Province(AdministrativeArea):
    class Meta(AdministrativeArea.Meta):
        verbose_name = "province"
        constraints = [
            models.UniqueConstraint(Lower("name"), name="province_unique_name"),
        ]


class Territory(AdministrativeArea):
    province = models.ForeignKey(
        Province, on_delete=models.PROTECT, related_name="territories", verbose_name="province"
    )

    class Meta(AdministrativeArea.Meta):
        verbose_name = "territoire"
        constraints = [
            models.UniqueConstraint("province", Lower("name"), name="territory_unique_name"),
        ]


class Sector(AdministrativeArea):
    territory = models.ForeignKey(
        Territory, on_delete=models.PROTECT, related_name="sectors", verbose_name="territoire"
    )

    class Meta(AdministrativeArea.Meta):
        verbose_name = "secteur"
        constraints = [
            models.UniqueConstraint("territory", Lower("name"), name="sector_unique_name"),
        ]


class ReferenceItem(TimeStampedModel):
    """Petite table de référence identifiée par un nom unique."""

    name = models.CharField("nom", max_length=100, unique=True)

    class Meta:
        abstract = True
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class StationType(ReferenceItem):
    class Meta(ReferenceItem.Meta):
        verbose_name = "type de point"
        verbose_name_plural = "types de point"


class Operator(ReferenceItem):
    class Meta(ReferenceItem.Meta):
        verbose_name = "exploitant"


class Product(ReferenceItem):
    class Meta(ReferenceItem.Meta):
        verbose_name = "produit"


class Service(ReferenceItem):
    class Meta(ReferenceItem.Meta):
        verbose_name = "service"


class Supplier(ReferenceItem):
    class Meta(ReferenceItem.Meta):
        verbose_name = "source d'approvisionnement"
        verbose_name_plural = "sources d'approvisionnement"


class Station(TimeStampedModel):
    """Station-service, dépôt ou détaillant."""

    class Status(models.TextChoices):
        OPERATIONAL = "operational", "Opérationnelle"
        UNDER_WORKS = "under_works", "En travaux"
        CLOSED = "closed", "Fermée temporairement"

    code = models.CharField("code", max_length=20, unique=True)
    name = models.CharField("nom", max_length=150)
    station_type = models.ForeignKey(
        StationType, on_delete=models.PROTECT, related_name="stations", verbose_name="type"
    )
    operator = models.ForeignKey(
        Operator, on_delete=models.PROTECT, related_name="stations", verbose_name="exploitant"
    )
    sector = models.ForeignKey(
        Sector, on_delete=models.PROTECT, related_name="stations", verbose_name="secteur"
    )
    address = models.CharField("adresse", max_length=255)
    location = models.PointField("position", srid=SRID)
    status = models.CharField(
        "statut", max_length=20, choices=Status.choices, default=Status.OPERATIONAL, db_index=True
    )
    storage_capacity_m3 = models.PositiveIntegerField(
        "capacité de stockage (m³)", null=True, blank=True
    )
    opening_time = models.TimeField("ouverture", null=True, blank=True)
    closing_time = models.TimeField("fermeture", null=True, blank=True)
    products = models.ManyToManyField(Product, blank=True, verbose_name="produits")
    services = models.ManyToManyField(Service, blank=True, verbose_name="services")
    suppliers = models.ManyToManyField(Supplier, blank=True, verbose_name="sources")

    class Meta:
        verbose_name = "point de distribution"
        verbose_name_plural = "points de distribution"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    @property
    def territory(self) -> Territory:
        return self.sector.territory

    @property
    def province(self) -> Province:
        return self.sector.territory.province
