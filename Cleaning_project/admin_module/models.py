from django.db import models
from user_management.models import User


class Zone(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Building(models.Model):
    name = models.CharField(max_length=100)
    zone = models.ForeignKey(Zone, on_delete=models.CASCADE, related_name='buildings')

    def __str__(self):
        return f"{self.name} ({self.zone.name})"

class Division(models.Model):
    name = models.CharField(max_length=100)
    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name='divisions')
    ma = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, limit_choices_to={'role': 'ma'}, related_name='ma_divisions')

    def __str__(self):
        return f"{self.name} ({self.building.name})"

class Activity(models.Model):
    name = models.CharField(max_length=200)
    division = models.ForeignKey(Division, on_delete=models.CASCADE, related_name='activities')
    frequency = models.CharField(max_length=50, choices=[('daily','Daily'), ('weekly','Weekly'), ('monthly','Monthly')])
    quality = models.CharField(max_length=100)
    week_days = models.JSONField(default=dict)  # e.g., {"week1": ["Mon","Tue"], "week2": ["Wed"]}

    def __str__(self):
        return f"{self.name} ({self.division.name})"

class Schedule(models.Model):
    division = models.ForeignKey(Division, on_delete=models.CASCADE)
    activity_name = models.CharField(max_length=255)

    # Frequency fields
    daily = models.BooleanField(default=False)
    weekly = models.BooleanField(default=False)
    monthly = models.BooleanField(default=False)

    # Hierarchy
    is_component = models.BooleanField(default=False)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, related_name='activities')

    def __str__(self):
        if self.is_component:
            return f"Component: {self.activity_name}"
        return f"Activity: {self.activity_name} (Under {self.parent.activity_name if self.parent else 'No Component'})"