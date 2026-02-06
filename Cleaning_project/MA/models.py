from django.db import models
from admin_module.models import Schedule, Division
from user_management.models import User
from django.utils.timezone import now


class MarkedSchedule(models.Model):
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE, related_name='marked_entries')
    division = models.ForeignKey(Division, on_delete=models.CASCADE, related_name='marked_schedules')
    marked_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    week_days = models.JSONField(default=list)  # default as list
    week_number = models.PositiveIntegerField(default=1)
    month = models.PositiveIntegerField(default=now().month)  # current month
    total_marked_days = models.PositiveIntegerField(default=0)  # auto-calculated

    # ✅ New quality field
    quality = models.CharField(max_length=255, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        days_count = 0

        if self.week_days:
            if isinstance(self.week_days, dict):
                for v in self.week_days.values():
                    if isinstance(v, list):
                        days_count += sum(1 for day in v if day not in ["", None])
            elif isinstance(self.week_days, list):
                days_count = sum(1 for d in self.week_days if d not in ["", None])
        else:
            days_count = 0

        self.total_marked_days = days_count
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.schedule.activity_name} - {self.division.name} (Week {self.week_number})"
