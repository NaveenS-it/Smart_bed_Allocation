import django_filters
from django import forms
from django.forms import TextInput, Select, DateInput
from .models import Patient, Doctor, Bed


class PatientFilter(django_filters.FilterSet):
    """Advanced filtering for patients"""
    
    # Search by name
    name = django_filters.CharFilter(
        field_name='name',
        lookup_expr='icontains',
        label='Patient Name'
    )
    
    # Filter by status
    status = django_filters.ChoiceFilter(
        field_name='status',
        choices=[('', '---------')] + list(Patient.STATUS_CHOICES),
        empty_label=None,
        label='Status'
    )
    
    # Filter by doctor
    doctor = django_filters.ModelChoiceFilter(
        queryset=Doctor.objects.filter(is_active=True).order_by('name'),
        empty_label='All Doctors',
        label='Assigned Doctor'
    )
    
    # Filter by bed/ward
    bed = django_filters.ModelChoiceFilter(
        queryset=Bed.objects.all().order_by('bed_number'),
        empty_label='All Beds',
        label='Hospital Bed'
    )
    
    # Order by
    o = django_filters.OrderingFilter(
        fields=(
            ('name', 'name'),
            ('admission_date', 'admission_date'),
            ('status', 'status'),
            ('-admission_date', 'most_recent'),
        ),
        empty_label=None,
        label='Sort By'
    )
    
    class Meta:
        model = Patient
        fields = []
        
