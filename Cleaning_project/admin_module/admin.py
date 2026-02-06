from django.contrib import admin
from .models import Zone, Building, Division, Activity, Schedule

admin.site.register(Zone)
admin.site.register(Building)
admin.site.register(Division)
admin.site.register(Activity)
admin.site.register(Schedule)
