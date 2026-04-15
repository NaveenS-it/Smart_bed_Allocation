from django.contrib import admin
from django.utils.html import format_html
from .models import Patient, Doctor, Bed


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    """Admin interface for Doctor model"""
    
    list_display = [
        'name',
        'specialization',
        'phone',
        'email',
        'is_active_badge',
        'created_at'
    ]
    list_filter = ['is_active', 'specialization', 'created_at']
    search_fields = ['name', 'phone', 'email', 'specialization']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Personal Information', {
            'fields': ('name', 'email', 'phone')
        }),
        ('Professional Details', {
            'fields': ('specialization', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def is_active_badge(self, obj):
        """Display active status as colored badge"""
        if obj.is_active:
            return format_html(
                '<span style="background-color: #28a745; color: white; padding: 3px 10px; border-radius: 3px;">Active</span>'
            )
        return format_html(
            '<span style="background-color: #6c757d; color: white; padding: 3px 10px; border-radius: 3px;">Inactive</span>'
        )
    is_active_badge.short_description = 'Status'


@admin.register(Bed)
class BedAdmin(admin.ModelAdmin):
    """Admin interface for Bed model"""
    
    list_display = ['bed_number', 'room_number', 'ward', 'occupancy_status', 'updated_at']
    list_filter = ['is_occupied', 'ward', 'created_at']
    search_fields = ['bed_number', 'room_number', 'ward']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Bed Information', {
            'fields': ('bed_number', 'room_number', 'ward')
        }),
        ('Status', {
            'fields': ('is_occupied',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def occupancy_status(self, obj):
        """Display occupancy status as colored badge"""
        if obj.is_occupied:
            return format_html(
                '<span style="background-color: #dc3545; color: white; padding: 3px 10px; border-radius: 3px;">Occupied</span>'
            )
        return format_html(
            '<span style="background-color: #28a745; color: white; padding: 3px 10px; border-radius: 3px;">Available</span>'
        )
    occupancy_status.short_description = 'Status'


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    """Admin interface for Patient model"""
    
    list_display = [
        'name',
        'age',
        'bed',
        'status_badge',
        'doctor',
        'admission_date',
        'is_active_patient'
    ]
    list_filter = [
        'status',
        'doctor',
        'bed__ward',
        'admission_date',
        'symptoms'
    ]
    search_fields = [
        'name',
        'phone',
        'email',
        'relative_name',
        'bed__bed_number'
    ]
    readonly_fields = [
        'admission_date',
        'updated_at',
        'discharge_date'
    ]
    date_hierarchy = 'admission_date'
    
    fieldsets = (
        ('Personal Information', {
            'fields': (
                'name',
                'age',
                'email',
                'phone',
                'date_of_birth',
                'address'
            )
        }),
        ('Emergency Contact', {
            'fields': (
                'relative_name',
                'relation',
                'relative_contact'
            ),
            'classes': ('collapse',)
        }),
        ('Medical Information', {
            'fields': (
                'symptoms',
                'prior_ailments',
                'status'
            )
        }),
        ('Hospital Assignment', {
            'fields': (
                'bed',
                'doctor',
                'doctor_notes',
                'doctor_visit_time'
            )
        }),
        ('Timeline', {
            'fields': (
                'admission_date',
                'discharge_date',
                'updated_at'
            ),
            'classes': ('collapse',)
        }),
    )
    
    def status_badge(self, obj):
        """Display patient status as colored badge"""
        badge_colors = {
            'critical': '#dc3545',
            'recovering': '#ffc107',
            'stable': '#17a2b8',
            'recovered': '#28a745',
            'discharged': '#6c757d',
            'deceased': '#000000',
        }
        color = badge_colors.get(obj.status, '#6c757d')
        display_text = obj.get_status_display()
        return format_html(
            f'<span style="background-color: {color}; color: white; padding: 5px 10px; border-radius: 3px;">{display_text}</span>'
        )
    status_badge.short_description = 'Status'
    
    def is_active_patient(self, obj):
        """Display if patient is currently admitted"""
        if obj.is_active:
            return format_html(
                '<span style="color: #28a745;">✓ Admitted</span>'
            )
        return format_html(
            '<span style="color: #6c757d;">✗ Not Admitted</span>'
        )
    is_active_patient.short_description = 'Currently Admitted'
    
    actions = ['mark_recovered', 'mark_discharged']
    
    def mark_recovered(self, request, queryset):
        """Admin action to mark patients as recovered"""
        updated = queryset.update(status='recovered')
        self.message_user(request, f'{updated} patient(s) marked as recovered.')
    mark_recovered.short_description = 'Mark selected patients as recovered'
    
    def mark_discharged(self, request, queryset):
        """Admin action to mark patients as discharged"""
        from django.utils import timezone
        updated = queryset.update(status='discharged', discharge_date=timezone.now())
        self.message_user(request, f'{updated} patient(s) marked as discharged.')
    mark_discharged.short_description = 'Mark selected patients as discharged'


admin.site.site_header = "Hospital Management System"
admin.site.site_title = "HMS Admin"
admin.site.index_title = "Welcome to Hospital Management System Admin"