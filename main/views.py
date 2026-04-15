from urllib import request

from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.models import User, auth
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.views.decorators.http import require_POST
from django.db.models import Q, Count
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .models import Patient, Doctor, Bed
from .filters import PatientFilter


def is_staff(user):
    """Check if user is staff member"""
    return user.is_staff or user.is_superuser


def login_view(request):
    """Handle user login"""
    
    # Redirect if already authenticated
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        
        # Validate inputs
        if not username or not password:
            messages.error(request, 'Username and password are required.')
            return redirect('login')
        
        # Authenticate user
        user = auth.authenticate(username=username, password=password)
        
        if user is not None:
            # Check if staff
            if user.is_staff or user.is_superuser:
                auth.login(request, user)
                messages.success(request, f'Welcome back, {user.first_name or username}!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Only staff members can access this system.')
                return redirect('login')
        else:
            messages.error(request, 'Invalid username or password.')
            return redirect('login')
    
    return render(request, 'main/login.html')


@login_required(login_url='login')
def logout_view(request):
    """Handle user logout"""
    auth.logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


@login_required(login_url='login')
@user_passes_test(is_staff)
def dashboard(request):
    """Display hospital dashboard with statistics"""
    
    try:
        # Get patient statistics
        all_patients = Patient.objects.all()
        total_patients = all_patients.count()
        
        # Status-based counts
        critical_count = all_patients.filter(status='critical').count()
        recovering_count = all_patients.filter(status='recovering').count()
        stable_count = all_patients.filter(status='stable').count()
        recovered_count = all_patients.filter(status='recovered').count()
        discharged_count = all_patients.filter(status='discharged').count()
        deceased_count = all_patients.filter(status='deceased').count()
        
        # Bed statistics
        total_beds = Bed.objects.count()
        occupied_beds = Bed.objects.filter(is_occupied=True).count()
        available_beds = total_beds - occupied_beds
        
        # Doctor statistics
        total_doctors = Doctor.objects.filter(is_active=True).count()
        doctors_active = Doctor.objects.filter(is_active=True).annotate(
            patient_count=Count('patients')
        ).order_by('-patient_count')[:5]
        
        # Recent admissions
        recent_patients = all_patients.order_by('-admission_date')[:5]
        
        context = {
            'total_patients': total_patients,
            'critical_count': critical_count,
            'recovering_count': recovering_count,
            'stable_count': stable_count,
            'recovered_count': recovered_count,
            'discharged_count': discharged_count,
            'deceased_count': deceased_count,
            
            'total_beds': total_beds,
            'occupied_beds': occupied_beds,
            'available_beds': available_beds,
            'occupancy_rate': round((occupied_beds / total_beds * 100) if total_beds else 0, 2),
            
            'total_doctors': total_doctors,
            'top_doctors': doctors_active,
            
            'recent_patients': recent_patients,
        }
        
        return render(request, 'main/dashboard.html', context)
    
    except Exception as e:
        messages.error(request, f'Error loading dashboard: {str(e)}')
        return render(request, 'main/dashboard.html', {'error': str(e)})


@login_required(login_url='login')
@user_passes_test(is_staff)
def add_patient(request):
    """Add a new patient to the system"""
    
    if request.method == 'POST':
        try:
            # Extract form data
            name = request.POST.get('name', '').strip()
            age = request.POST.get('age', '')
            email = request.POST.get('email', '').strip()
            phone = request.POST.get('phone', '').strip()
            address = request.POST.get('address', '').strip()
            date_of_birth = request.POST.get('date_of_birth', '')
            
            symptoms = request.POST.getlist('symptoms')
            prior_ailments = request.POST.get('prior_ailments', '').strip()
            
            bed_id = request.POST.get('bed', '')
            doctor_id = request.POST.get('doctor', '')
            status = request.POST.get('status', 'recovering')
            
            relative_name = request.POST.get('relative_name', '').strip()
            relative_contact = request.POST.get('relative_contact', '').strip()
            relation = request.POST.get('relation', '').strip()
            
            # Validate required fields
            if not all([name, age, phone, address]):
                messages.error(request, 'Please fill in all required fields.')
                return redirect('add_patient')
            
            # Validate age
            try:
                age = int(age)
                if age < 0 or age > 150:
                    messages.error(request, 'Age must be between 0 and 150.')
                    return redirect('add_patient')
            except ValueError:
                messages.error(request, 'Age must be a valid number.')
                return redirect('add_patient')
            
            # Get or validate bed
            if not bed_id:
                messages.error(request, 'Please select a bed.')
                return redirect('add_patient')
            
            bed = get_object_or_404(Bed, id=bed_id)
            
            if bed.is_occupied:
                messages.error(request, 'Selected bed is already occupied.')
                return redirect('add_patient')
            
            # Get doctor if provided
            doctor = None
            if doctor_id:
                doctor = get_object_or_404(Doctor, id=doctor_id)
            
            # Create patient
            patient = Patient.objects.create(
                name=name,
                age=age,
                email=email,
                phone=phone,
                address=address,
                date_of_birth=date_of_birth if date_of_birth else None,
                symptoms=symptoms,
                prior_ailments=prior_ailments,
                bed=bed,
                doctor=doctor,
                status=status,
                relative_name=relative_name,
                relative_contact=relative_contact,
                relation=relation,
            )
            
            # Mark bed as occupied
            bed.is_occupied = True
            bed.save(update_fields=['is_occupied', 'updated_at'])
            
            messages.success(request, f'Patient {name} has been successfully added.')
            return redirect('patient_detail', pk=patient.id)
        
        except Exception as e:
            messages.error(request, f'Error adding patient: {str(e)}')
            return redirect('add_patient')
    
    # GET request - show form
    available_beds = Bed.objects.filter(is_occupied=False)
    doctors = Doctor.objects.filter(is_active=True)
    
    context = {
        'available_beds': available_beds,
        'doctors': doctors,
        'status_choices': Patient.STATUS_CHOICES,
        'symptom_choices': Patient.SYMPTOMS,
    }
    
    return render(request, 'main/add_patient.html', context)


@login_required(login_url='login')
@user_passes_test(is_staff)
def patient_detail(request, pk):
    """View and update patient details"""
    
    patient = get_object_or_404(Patient, id=pk)
    
    if request.method == 'POST':
        try:
            # Update patient information
            patient.phone = request.POST.get('phone', patient.phone).strip()
            patient.email = request.POST.get('email', patient.email).strip()
            patient.address = request.POST.get('address', patient.address).strip()
            
            # Update emergency contact
            patient.relative_name = request.POST.get('relative_name', patient.relative_name).strip()
            patient.relative_contact = request.POST.get('relative_contact', patient.relative_contact).strip()
            patient.relation = request.POST.get('relation', patient.relation).strip()
            
            # Update medical information
            doctor_id = request.POST.get('doctor')
            if doctor_id:
                try:
                    patient.doctor = Doctor.objects.get(id=doctor_id)
                except Doctor.DoesNotExist:
                    messages.warning(request, 'Selected doctor not found.')
            
            patient.doctor_notes = request.POST.get('doctor_notes', patient.doctor_notes).strip()
            patient.doctor_visit_time = request.POST.get('doctor_visit_time') or patient.doctor_visit_time
            
            # Update status
            new_status = request.POST.get('status', patient.status)
            if new_status in dict(Patient.STATUS_CHOICES):
                old_status = patient.status
                patient.status = new_status
                
                # If discharged, mark bed as available and set discharge date
                if new_status == 'discharged' and old_status != 'discharged':
                    patient.discharge_date = timezone.now()
                    if patient.bed:
                        patient.bed.is_occupied = False
                        patient.bed.save(update_fields=['is_occupied', 'updated_at'])
            
            patient.save()
            messages.success(request, 'Patient information updated successfully.')
            return redirect('patient_detail', pk=patient.id)
        
        except Exception as e:
            messages.error(request, f'Error updating patient: {str(e)}')
            return redirect('patient_detail', pk=patient.id)
    
    doctors = Doctor.objects.filter(is_active=True)
    context = {
        'patient': patient,
        'doctors': doctors,
        'status_choices': Patient.STATUS_CHOICES,
        'length_of_stay': patient.length_of_stay,
    }
    
    return render(request, 'main/patient.html', context)


@login_required(login_url='login')
@user_passes_test(is_staff)
@login_required(login_url='login')
@user_passes_test(is_staff)
def patient_list(request):
    """Display list of all patients with filtering"""
    
    patients = Patient.objects.select_related('doctor', 'bed').all()
    
    # Apply filters
    patient_filter = PatientFilter(request.GET, queryset=patients)
    patients = patient_filter.qs
    
    # Pagination
    paginator = Paginator(patients, 15)  # 15 patients per page
    page = request.GET.get('page')
    
    try:
        patients = paginator.page(page)
    except PageNotAnInteger:
        patients = paginator.page(1)
    except EmptyPage:
        patients = paginator.page(paginator.num_pages)
    
    context = {
        'patients': patients,
        'filter': patient_filter,
        'total_patients': paginator.count,
    }
    
    return render(request, 'main/patient_list.html', context)


@login_required(login_url='login')
@user_passes_test(is_staff)
@require_POST
@csrf_exempt
def discharge_patient(request, pk):
    """Discharge a patient from hospital"""
    
    try:
        patient = get_object_or_404(Patient, id=pk)
        
        if patient.status == 'discharged':
            messages.info(request, 'Patient is already discharged.')
        else:
            patient.status = 'discharged'
            patient.discharge_date = timezone.now()
            patient.save()
            
            # Free up the bed
            if patient.bed:
                patient.bed.is_occupied = False
                patient.bed.save(update_fields=['is_occupied', 'updated_at'])
            
            messages.success(request, f'{patient.name} has been discharged.')
    
    except Exception as e:
        messages.error(request, f'Error discharging patient: {str(e)}')
    
    return redirect('patient_detail', pk=pk)


@csrf_exempt
@login_required(login_url='login')
def autosuggest(request):
    """Auto-complete suggestions for patient names"""
    
    term = request.GET.get('term', '').strip()
    
    if len(term) < 2:
        return JsonResponse([], safe=False)
    
    patients = Patient.objects.filter(
        name__icontains=term
    ).values_list('name', flat=True).distinct()[:10]
    
    names = list(patients)
    return JsonResponse(names, safe=False)


@csrf_exempt
@login_required(login_url='login')
def autodoctor(request):
    """Auto-complete suggestions for doctor names"""
    
    term = request.GET.get('term', '').strip()
    
    if len(term) < 2:
        return JsonResponse([], safe=False)
    
    doctors = Doctor.objects.filter(
        name__icontains=term,
        is_active=True
    ).values_list('name', flat=True).distinct()[:10]
    
    names = list(doctors)
    return JsonResponse(names, safe=False)


@login_required(login_url='login')
def info(request):
    """Display system information"""
    
    context = {
        'total_patients': Patient.objects.count(),
        'total_doctors': Doctor.objects.filter(is_active=True).count(),
        'total_beds': Bed.objects.count(),
        'active_patients': Patient.objects.filter(status__in=['critical', 'recovering', 'stable']).count(),
    }
    
    return render(request, 'main/info.html', context)