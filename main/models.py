from django.db import models
from django.core.validators import RegexValidator, MinValueValidator
from django.utils import timezone
from multiselectfield import MultiSelectField


class Doctor(models.Model):
    """Model for hospital doctors"""
    
    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="Doctor's full name"
    )
    specialization = models.CharField(
        max_length=100,
        default="General Practice",
        help_text="Medical specialization"
    )
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message='Phone number must be valid'
    )
    phone = models.CharField(
        max_length=15,
        validators=[phone_regex],
        blank=True,
        help_text="Doctor's contact number"
    )
    email = models.EmailField(unique=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        verbose_name_plural = "Doctors"
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['is_active']),
        ]
    
    def __str__(self):
        return f"{self.name} - {self.specialization}"
    
    def __repr__(self):
        return f"<Doctor: {self.name}>"


class Bed(models.Model):
    """Model for hospital beds"""
    
    bed_number = models.CharField(
        max_length=20,
        unique=True,
        help_text="Unique bed identifier (e.g., A101, B205)"
    )
    room_number = models.CharField(
        max_length=10,
        blank=True,
        help_text="Room number if applicable"
    )
    ward = models.CharField(
        max_length=50,
        default="General Ward",
        help_text="Ward name (e.g., ICU, General Ward)"
    )
    is_occupied = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['bed_number']
        verbose_name_plural = "Beds"
        indexes = [
            models.Index(fields=['is_occupied']),
            models.Index(fields=['ward']),
        ]
    
    def __str__(self):
        status = "Occupied" if self.is_occupied else "Available"
        return f"Bed {self.bed_number} ({status})"
    
    def __repr__(self):
        return f"<Bed: {self.bed_number}>"


class Patient(models.Model):
    """Model for hospital patients"""
    
    # Status choices
    STATUS_CHOICES = [
        ('critical', 'Critical'),
        ('recovering', 'Recovering'),
        ('stable', 'Stable'),
        ('recovered', 'Recovered'),
        ('discharged', 'Discharged'),
        ('deceased', 'Deceased'),
    ]
    
    # Symptoms choices
    SYMPTOMS = [
        ('fever', 'Fever'),
        ('dry_cough', 'Dry Cough'),
        ('tiredness', 'Tiredness'),
        ('aches_pain', 'Aches and Pains'),
        ('sore_throat', 'Sore Throat'),
        ('diarrhoea', 'Diarrhoea'),
        ('loss_taste_smell', 'Loss of Taste or Smell'),
        ('difficulty_breathing', 'Difficulty in Breathing'),
        ('chest_pain', 'Chest Pain or Pressure'),
        ('loss_speech_movement', 'Loss of Speech or Movement'),
    ]
    
    # Personal information
    name = models.CharField(max_length=100)
    age = models.PositiveIntegerField(
        validators=[MinValueValidator(0)],
        default=0,
        help_text="Patient's age in years"
    )
    email = models.EmailField(blank=True, default='')
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message='Phone number must be valid'
    )
    phone = models.CharField(
        max_length=15,
        validators=[phone_regex],
        default='',
        help_text="Patient's contact number"
    )
    address = models.TextField(default='', help_text="Complete address")
    date_of_birth = models.DateField(null=True, blank=True)
    
    # Medical information
    symptoms = MultiSelectField(
        choices=SYMPTOMS,
        null=True,
        blank=True,
        default=list,
        help_text="Select applicable symptoms"
    )
    prior_ailments = models.TextField(
        blank=True,
        default='',
        help_text="Previous medical conditions (comma-separated)"
    )
    
    # Hospital information
    bed = models.ForeignKey(
        Bed,
        on_delete=models.SET_NULL,
        null=True,
        related_name='patients'
    )
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='patients'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='recovering'
    )
    
    # Doctor's notes and visits
    doctor_notes = models.TextField(
        blank=True,
        help_text="Medical notes from doctor"
    )
    doctor_visit_time = models.TimeField(
        null=True,
        blank=True,
        help_text="Scheduled doctor visit time"
    )
    
    # Emergency contact
    relative_name = models.CharField(
        max_length=100,
        blank=True,
        default='',
        help_text="Emergency contact name"
    )
    relative_contact = models.CharField(
        max_length=15,
        blank=True,
        default='',
        validators=[phone_regex],
        help_text="Emergency contact number"
    )
    relation = models.CharField(
        max_length=50,
        blank=True,
        default='',
        help_text="Relation to patient (e.g., Father, Mother)"
    )
    
    # Timestamps
    admission_date = models.DateTimeField(default=timezone.now)
    discharge_date = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-admission_date']
        verbose_name_plural = "Patients"
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['bed']),
            models.Index(fields=['doctor']),
            models.Index(fields=['-admission_date']),
        ]
    
    def __str__(self):
        return f"{self.name} (Bed: {self.bed})"
    
    def __repr__(self):
        return f"<Patient: {self.name}>"
    
    def get_status_display_badge(self):
        """Return Bootstrap badge class for status"""
        badge_map = {
            'critical': 'danger',
            'recovering': 'warning',
            'stable': 'info',
            'recovered': 'success',
            'discharged': 'secondary',
            'deceased': 'dark',
        }
        return badge_map.get(self.status, 'secondary')
    
    @property
    def is_active(self):
        """Check if patient is currently admitted"""
        return self.status in ['critical', 'recovering', 'stable']
    
    @property
    def length_of_stay(self):
        """Calculate days in hospital"""
        end_date = self.discharge_date or timezone.now()
        return (end_date - self.admission_date).days




