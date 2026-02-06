from django.urls import path
from . import views

app_name = 'admin_module'

urlpatterns = [
    path('dashboard/', views.admin_dashboard, name='dashboard'),
    path('create_structure/', views.create_structure, name='create_structure'),
    path('create_schedule/', views.create_schedule, name='create_schedule'),
    path('assign_ma/', views.assign_ma, name='assign_ma'),
    path('view_summary/', views.building_list, name='view_summary'),  # shows building cards
    path('view_summary/<int:building_id>/', views.building_summary, name='building_summary'), 
    path('create-ma/', views.create_ma, name='create_ma'),
    # Zones
    
    path('delete_zone/', views.delete_zone, name='delete_zone'),
    path('delete_building/', views.delete_building, name='delete_building'),
    path('delete_division/', views.delete_division, name='delete_division'),

]
