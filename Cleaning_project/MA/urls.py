from django.urls import path
from .views import view_schedule
from .views import MA_dashboard

app_name = 'MA'

urlpatterns = [
    path('dashboard/', MA_dashboard, name='dashboard'),
    path('view_schedule/<int:division_id>/', view_schedule, name='view_schedule_division'),

]
