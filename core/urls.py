"""
URL configuration for core app
"""
from django.urls import path
from . import views

#app_name = 'core'  # Namespace cho core

urlpatterns = [
    # Authentication
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Dashboard
    path('', views.dashboard_view, name='home'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    
    # Users
    path('users/', views.user_list_view, name='user_list'),
    path('users/<int:pk>/', views.user_detail_view, name='user_detail'),
    path('users/create/', views.user_create_view, name='user_create'),
    path('users/<int:pk>/update/', views.user_update_view, name='user_update'),
    path('users/<int:pk>/delete/', views.user_delete_view, name='user_delete'),
    
    # Groups
    path('groups/', views.group_list_view, name='group_list'),
    path('groups/<int:pk>/', views.group_detail_view, name='group_detail'),
    path('groups/create/', views.group_create_view, name='group_create'),
    path('groups/<int:pk>/update/', views.group_update_view, name='group_update'),
    path('groups/<int:pk>/delete/', views.group_delete_view, name='group_delete'),
    
    # Permissions
    path('permissions/', views.permission_list_view, name='permission_list'),
]
