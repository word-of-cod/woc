from django.contrib.auth import views as auth_views
from django.urls import path
from src import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('matches/', views.matches, name='matches'),
    path(
        'refresh-betting-lines/',
        views.refresh_betting_lines,
        name='refresh_betting_lines',
    ),
    path('players/', views.players, name='players'),
    path('teams/', views.teams, name='teams'),
    path(
        'login/',
        auth_views.LoginView.as_view(template_name='login.html'),
        name='login',
    ),
    # Django only accepts logout via POST (the nav submits a small form).
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
]
