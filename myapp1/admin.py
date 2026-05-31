from django.contrib import admin
from .models import Department, Doctor, Appointment


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_name', 'department')

    def get_name(self, obj):
        if obj.user:
            return obj.user.username
        return "No User"

    get_name.short_description = 'Doctor Name'


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user',
        'doctor',
        'department',
        'date',
        'time',
        'status'
    )

    list_filter = ('department', 'doctor', 'date', 'status')
    search_fields = ('user__username', 'doctor__user__username')