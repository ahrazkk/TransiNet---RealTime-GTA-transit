from django.urls import path
from . import views

urlpatterns = [
    # Public endpoints
    path('historical/',      views.HistoricalDataView.as_view(),  name='historical'),
    path('trends/',          views.TrendsView.as_view(),          name='trends'),
    path('predictions/',     views.PredictionsView.as_view(),     name='predictions'),
    path('schedules/',       views.SchedulesView.as_view(),       name='schedules'),
    path('vehicles/',        views.VehiclesView.as_view(),        name='vehicles'),

    # Protected admin endpoint
    path('adjust-schedule/', views.AdjustScheduleView.as_view(), name='adjust-schedule'),
]
