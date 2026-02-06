from django.shortcuts import render, redirect
from .models import Zone, Building, Division, Activity, Schedule
from user_management.models import User
from MA.models import MarkedSchedule
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

from django.db.models import Sum

# ========================
# Admin Dashboard
# ========================
@login_required
def admin_dashboard(request):
    return render(request, 'admin_module/admin_dashboard.html')


# ========================
# Create Zones, Buildings, Divisions
# ========================
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import Zone, Building, Division

def create_structure(request):
    zones = Zone.objects.all()
    buildings = Building.objects.select_related('zone').all()
    divisions = Division.objects.select_related('building', 'building__zone').all()

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'add_zone':
            zone_name = request.POST.get('zone')
            Zone.objects.create(name=zone_name)
            messages.success(request, 'Zone added successfully!')
            return redirect('admin_module:create_structure')

        elif action == 'add_building':
            zone_id = request.POST.get('zone_id')
            building_name = request.POST.get('building')
            if zone_id:
                Building.objects.create(name=building_name, zone_id=zone_id)
                messages.success(request, 'Building added successfully!')
            else:
                messages.error(request, 'Please select a zone!')
            return redirect('admin_module:create_structure')

        elif action == 'add_division':
            building_id = request.POST.get('building_id')
            division_name = request.POST.get('division')
            if building_id:
                Division.objects.create(name=division_name, building_id=building_id)
                messages.success(request, 'Division added successfully!')
            else:
                messages.error(request, 'Please select a building!')
            return redirect('admin_module:create_structure')

    return render(request, 'admin_module/create_structure.html', {
        'zones': zones,
        'buildings': buildings,
        'divisions': divisions
    })


def delete_zone(request):
    if request.method == 'POST':
        zone_id = request.POST.get('zone_id')
        if zone_id:
            Zone.objects.filter(id=zone_id).delete()
            messages.success(request, 'Zone deleted successfully!')
    return redirect('admin_module:create_structure')


def delete_building(request):
    if request.method == 'POST':
        building_id = request.POST.get('building_id')
        if building_id:
            Building.objects.filter(id=building_id).delete()
            messages.success(request, 'Building deleted successfully!')
    return redirect('admin_module:create_structure')


def delete_division(request):
    if request.method == 'POST':
        division_id = request.POST.get('division_id')
        if division_id:
            Division.objects.filter(id=division_id).delete()
            messages.success(request, 'Division deleted successfully!')
    return redirect('admin_module:create_structure')



# ========================
# Assign MA to Division
# ========================
@login_required
def assign_ma(request):
    if request.method == 'POST':
        division = Division.objects.get(id=request.POST['division_id'])
        ma = User.objects.get(id=request.POST['ma_id'])
        division.ma = ma
        division.save()
    divisions = Division.objects.all()
    mas = User.objects.filter(role='ma')
    return render(request, 'admin_module/assignMA.html', {'divisions': divisions, 'mas': mas})


# ========================
# Create/Edit Schedule
# ========================
@login_required
def create_schedule(request):
    divisions = Division.objects.all()

    if request.method == 'POST':
        division_id = request.POST['division_id']
        division = Division.objects.get(id=division_id)

        current_component = None  # keep track of last added component

        for key, value in request.POST.items():
            if key.startswith('component_'):
                # Create a component schedule
                current_component = Schedule.objects.create(
                    division=division,
                    activity_name=value,
                    daily=False,
                    weekly=False,
                    monthly=False,
                    is_component=True,
                    parent=None
                )

            elif key.startswith('activity_'):
                index = key.split('_')[1]
                activity_name = value
                daily = True if request.POST.get(f'daily_{index}') else False
                weekly = True if request.POST.get(f'weekly_{index}') else False
                monthly = True if request.POST.get(f'monthly_{index}') else False

                # Link to the current component
                Schedule.objects.create(
                    division=division,
                    activity_name=activity_name,
                    daily=daily,
                    weekly=weekly,
                    monthly=monthly,
                    is_component=False,
                    parent=current_component  # connect activity to component
                )

        return redirect('admin_module:dashboard')

    return render(request, 'admin_module/create_schedule.html', {'divisions': divisions})


@login_required
def building_list(request):
    buildings = Building.objects.all()
    return render(request, 'admin_module/building_list.html', {'buildings': buildings})




@login_required
def building_summary(request, building_id):
    building = Building.objects.prefetch_related('divisions').get(id=building_id)
    divisions = building.divisions.all()

    # Collect all unique activities
    activity_names = set()
    for division in divisions:
        schedules = Schedule.objects.filter(division=division)
        for schedule in schedules:
            if schedule.is_component:
                activity_names.update([a.activity_name for a in schedule.activities.all()])
            else:
                activity_names.add(schedule.activity_name)

    activity_names = sorted(list(activity_names))
    activities_data = []

    for idx, activity_name in enumerate(activity_names, start=1):
        row = {
            'item_no': idx,
            'activity_name': activity_name,
            'frequency': '-',
            'divisions': [],
            'total_days_average': 0,
            'total_quality_average': 0
        }

        # Determine frequency
        schedule_for_freq = None
        for division in divisions:
            schedule_for_freq = Schedule.objects.filter(division=division, activity_name=activity_name).first()
            if not schedule_for_freq:
                for comp in Schedule.objects.filter(division=division, is_component=True):
                    activity = comp.activities.filter(activity_name=activity_name).first()
                    if activity:
                        schedule_for_freq = activity
                        break
            if schedule_for_freq:
                break

        if schedule_for_freq:
            freq_list = []
            if getattr(schedule_for_freq, 'daily', False):
                freq_list.append('Daily')
            if getattr(schedule_for_freq, 'weekly', False):
                freq_list.append('Weekly')
            if getattr(schedule_for_freq, 'monthly', False):
                freq_list.append('Monthly')
            row['frequency'] = ', '.join(freq_list) if freq_list else '-'

        # Division-wise totals
        total_days_sum = 0
        total_quality_sum = 0
        numeric_quality_count = 0  # count only numeric qualities for average

        for division in divisions:
            schedule = Schedule.objects.filter(division=division, activity_name=activity_name).first()
            if not schedule:
                for comp in Schedule.objects.filter(division=division, is_component=True):
                    activity = comp.activities.filter(activity_name=activity_name).first()
                    if activity:
                        schedule = activity
                        break

            if schedule:
                total_days = MarkedSchedule.objects.filter(
                    schedule=schedule,
                    division=division
                ).aggregate(total=Sum('total_marked_days'))['total'] or 0

                marked = MarkedSchedule.objects.filter(
                    schedule=schedule,
                    division=division
                ).order_by('-created_at').first()

                # Use quality as-is for display
                quality = marked.quality if marked and marked.quality else '-'

                # Extract numeric value if quality is a percentage like "70%"
                numeric_quality = None
                if isinstance(quality, str) and quality.endswith('%'):
                    try:
                        numeric_quality = float(quality.strip('%'))
                    except:
                        numeric_quality = None

                if numeric_quality is not None:
                    total_quality_sum += numeric_quality
                    numeric_quality_count += 1

                total_days_sum += total_days

                row['divisions'].append({
                    'schedule_id': schedule.id,
                    'division_id': division.id,
                    'total_days': total_days,
                    'quality': quality
                })
            else:
                row['divisions'].append({
                    'schedule_id': None,
                    'division_id': None,
                    'total_days': '-',
                    'quality': '-'
                })

        # Average calculations
        row['total_days_average'] = round(total_days_sum / len(divisions), 2) if divisions else '-'
        row['total_quality_average'] = round(total_quality_sum / numeric_quality_count, 2) if numeric_quality_count > 0 else '-'

        activities_data.append(row)

    summary_data = {
        'building': building.name,
        'divisions': divisions,
        'activities': activities_data
    }

    return render(request, 'admin_module/view_summary.html', {'summary_data': [summary_data], 'building_id': building.id})




# ========================
# create MA
# ========================

@login_required
def create_ma(request):
    if request.user.role != 'admin':  # Only admin can access this
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'status': 'error', 'message': 'Not authorized'})
        messages.error(request, "You are not authorized to access this page.")
        return redirect('admin_module:dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')

        if User.objects.filter(username=username).exists():
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'status': 'error', 'message': 'Username already exists'})
            messages.error(request, "Username already exists.")
        else:
            User.objects.create_user(
                username=username,
                email=email,
                password=password,
                role='ma'
            )
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'status': 'success',
                    'message': 'Management Assistant created successfully!',
                    'username': username,
                    'email': email
                })
            messages.success(request, "Management Assistant created successfully!")
            return redirect('admin_module:create_ma')

    mas = User.objects.filter(role='ma')  # List all MAs
    return render(request, 'admin_module/create_ma.html', {'mas': mas})
