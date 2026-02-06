from django.shortcuts import render, redirect
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from admin_module.models import Schedule, Division
from .models import MarkedSchedule
from django.utils.timezone import now

@login_required
def MA_dashboard(request):
    user = request.user
    divisions = Division.objects.filter(ma=user)
    return render(request, 'MA/MA_dashboard.html', {'divisions': divisions})


@login_required
def view_schedule(request, division_id):
    user = request.user
    current_week = int(request.GET.get('week', 1))
    all_weeks = range(1, 6)
    week_days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    current_month = now().month

    # Ensure division belongs to current MA
    division = Division.objects.get(id=division_id, ma=user)
    schedules = Schedule.objects.filter(division=division).order_by('id')

    hierarchical_schedules = []

    for schedule in schedules:
        # Frequency display
        freq_list = []
        if schedule.daily:
            freq_list.append("Daily")
        if schedule.weekly:
            freq_list.append("Weekly")
        if schedule.monthly:
            freq_list.append("Monthly")
        schedule.frequency_display = ", ".join(freq_list)

        # Handle children
        if schedule.is_component:
            schedule.children_list = schedule.activities.all().order_by('id')
        else:
            schedule.children_list = [schedule]

        for activity in schedule.children_list:
            freq_list = []
            if activity.daily:
                freq_list.append("Daily")
            if activity.weekly:
                freq_list.append("Weekly")
            if activity.monthly:
                freq_list.append("Monthly")
            activity.frequency_display = ", ".join(freq_list)

            activity.marked_days_by_week = {}
            activity.quality = None  # default

            # Fetch existing markings for this activity
            for w in all_weeks:
                marked = MarkedSchedule.objects.filter(
                    schedule=activity,
                    division=division,
                    week_number=w,
                    month=current_month
                ).first()
                if marked:
                    activity.marked_days_by_week[w] = marked.week_days
                    # store last known quality
                    activity.quality = marked.quality
                else:
                    activity.marked_days_by_week[w] = []

        hierarchical_schedules.append(schedule)

    # Handle POST - save marks and quality
    if request.method == 'POST':
        for schedule in hierarchical_schedules:
            for activity in schedule.children_list:
                # Quality field per activity
                quality_field = f"quality_{activity.id}"
                quality_value = request.POST.get(quality_field, "").strip()

                for w in all_weeks:
                    marked_days = []

                    if activity.daily:
                        for d in week_days:
                            field_name = f"days_{activity.id}_week_{w}_{d}"
                            if request.POST.get(field_name):
                                marked_days.append(d)

                    elif activity.weekly:
                        field_name = f"days_{activity.id}_week_{w}"
                        if request.POST.get(field_name):
                            marked_days = ["Week"]

                    elif activity.monthly:
                        field_name = f"days_{activity.id}_week_{w}"
                        if request.POST.get(field_name):
                            marked_days = ["Month"]

                    # Save or update record
                    marked_entry, created = MarkedSchedule.objects.get_or_create(
                        schedule=activity,
                        division=division,
                        week_number=w,
                        month=current_month,
                        defaults={
                            'marked_by': user,
                            'week_days': marked_days,
                            'quality': quality_value
                        }
                    )

                    if not created:
                        if marked_days:
                            marked_entry.week_days = marked_days
                        marked_entry.quality = quality_value
                        marked_entry.marked_by = user
                        marked_entry.save()

        return redirect(f"{reverse('MA:view_schedule_division', args=[division_id])}?week={current_week}")

    context = {
        'division': division,
        'schedules': hierarchical_schedules,
        'week_days': week_days,
        'weeks': all_weeks,
        'current_week': current_week,
    }

    return render(request, 'MA/view_schedule.html', context)
