from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import Department, Schedule, Appointment, MedicalRecord


class ScheduleInline(admin.TabularInline):
    model = Schedule
    extra = 0
    fields = ('day_of_week', 'start_time', 'end_time', 'is_available')


class MedicalRecordInline(admin.StackedInline):
    model = MedicalRecord
    can_delete = False
    verbose_name_plural = 'Medical Record'
    fields = ('diagnosis', 'prescription', 'tests_recommended', 'follow_up_date', 'notes')


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'floor', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)
    list_editable = ('is_active',)


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'day_of_week', 'start_time', 'end_time', 'is_available')
    list_filter = ('day_of_week', 'is_available')
    search_fields = ('doctor__user__first_name', 'doctor__user__last_name', 'specialization')
    list_editable = ('is_available',)
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('doctor__user')


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('patient', 'symptoms_summary', 'appointment_date', 'appointment_time', 'end_time', 'status', 'duration')
    list_filter = ('status', 'appointment_date')
    search_fields = ('patient__user__first_name', 'patient__user__last_name', 'symptoms')
    date_hierarchy = 'appointment_date'
    list_editable = ('status',)
    inlines = [MedicalRecordInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('patient', 'appointment_date', 'appointment_time', 'end_time', 'status')
        }),
        ('Medical Information', {
            'fields': ('reason_for_visit', 'symptoms', 'notes'),
        }),
    )
    
    def symptoms_summary(self, obj):
        return obj.symptoms[:50] + "..." if len(obj.symptoms) > 50 else obj.symptoms
    symptoms_summary.short_description = 'Symptoms'
    
    def duration(self, obj):
        return f"{obj.duration_minutes} minutes"
    duration.short_description = 'Duration'
    
    actions = ['confirm_appointments', 'cancel_appointments', 'mark_completed']
    
    def confirm_appointments(self, request, queryset):
        queryset.update(status='CONFIRMED')
        self.message_user(request, f"{queryset.count()} appointments confirmed.")
    confirm_appointments.short_description = "Confirm selected appointments"
    
    def cancel_appointments(self, request, queryset):
        queryset.update(status='CANCELLED')
        self.message_user(request, f"{queryset.count()} appointments cancelled.")
    cancel_appointments.short_description = "Cancel selected appointments"
    
    def mark_completed(self, request, queryset):
        queryset.update(status='COMPLETED')
        self.message_user(request, f"{queryset.count()} appointments marked as completed.")
    mark_completed.short_description = "Mark selected appointments as completed"
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('patient__user').filter(
            doctor__isnull=True,
            department__isnull=True
        ).exclude(symptoms='')


@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ('appointment_link', 'diagnosis_summary', 'follow_up_date')
    search_fields = ('appointment__patient__user__first_name', 'appointment__patient__user__last_name',
                     'diagnosis')
    date_hierarchy = 'created_at'
    
    def appointment_link(self, obj):
        url = reverse('admin:appointments_appointment_change', args=[obj.appointment.pk])
        return format_html('<a href="{}">{}</a>', url, obj.appointment)
    appointment_link.short_description = 'Appointment'
    
    def diagnosis_summary(self, obj):
        return obj.diagnosis[:50] + "..." if len(obj.diagnosis) > 50 else obj.diagnosis
    diagnosis_summary.short_description = 'Diagnosis Summary'
