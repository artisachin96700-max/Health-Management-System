from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.contrib.messages import get_messages
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.admin.views.decorators import staff_member_required

from datetime import date
import random, time, qrcode, io, base64

from .models import (
    Department, Doctor, Appointment,
    Prescription, Activity, PatientProfile
)




#admin Login

@staff_member_required(login_url='admin_login')
@never_cache
def admin_dashboard(request):

    total_users = User.objects.filter(is_staff=False).count()
    total_doctors = Doctor.objects.count()
    total_appointments = Appointment.objects.count()
    total_departments = Department.objects.count()

    today_appointments = Appointment.objects.filter(date=date.today()).count()

    recent_appointments = Appointment.objects.select_related(
        'doctor', 'department'
    ).order_by('-created_at')[:5]

    context = {
        "total_users": total_users,
        "total_doctors": total_doctors,
        "total_appointments": total_appointments,
        "total_departments": total_departments,
        "today_appointments": today_appointments,
        "recent_appointments": recent_appointments,
    }

    return render(request, "admin_dashboard.html", context)



#numbers in doctor dashboard
@login_required
@never_cache
def doctor_dashboard(request):

    doctor = Doctor.objects.get(user=request.user)

    appointments = Appointment.objects.filter(
        doctor=doctor   
    )

    today = date.today()

    context = {
        "appointments": appointments,
        "today_appointments": appointments.filter(date=today).count(),
        "total_patients": appointments.values('user').distinct().count(),
        "pending_reports": appointments.filter(status="Pending").count(),
        "completed": appointments.filter(status="Accepted").count(),
    }

    return render(request, "doctor_dashboard.html", context)
# ---------------- MASTER DECORATOR ----------------
def patient_required(view_func):
    return login_required(never_cache(view_func), login_url='patient_login')


# ---------------- HOME ----------------
def home(request): return render(request, 'index.html')
def about(request): return render(request, 'about.html')
def services(request): return render(request, 'services.html')
def contact(request): return render(request, 'contact.html')
def facilities(request): return render(request, 'facilities.html')
def register(request): return render(request, 'register.html')


# ---------------- DEPARTMENTS ----------------
def cardiology(request): return render(request, 'cardiology.html')
def cardiology_doctors(request): return render(request, 'cardiology_doctors.html')

def neurology(request): return render(request, 'neurology.html')
def neurology_doctors(request): return render(request, 'neurology_doctors.html')

def general(request): return render(request, 'general.html')
def general_doctors(request): return render(request, 'general_doctors.html')

def pediatrics(request): return render(request, 'pediatrics.html')
def pediatrics_doctors(request): return render(request, 'pediatrics_doctors.html')

def radiology(request): return render(request, 'radiology.html')
def radiology_doctors(request): return render(request, 'radiology_doctors.html')

def dermatology(request): return render(request, 'dermatology.html')
def dermatology_doctors(request): return render(request, 'dermatology_doctors.html')


def emergency(request): return render(request, 'emergency.html')

@patient_required
def appointment(request):
    departments = Department.objects.all()
    return render(request, 'appointment.html', {'departments': departments})


@login_required(login_url='patient_login')
def pharmacy(request):
    return render(request, 'pharmacy.html')


@login_required(login_url='patient_login')
def lab_tests(request):
    return render(request, 'lab_tests.html')


@login_required(login_url='patient_login')
def health_records(request):
    return render(request, 'health_records.html')


# ---------------- APPOINTMENT ----------------
def login_required_redirect(request):
    if not request.user.is_authenticated:
        return redirect('patient_login')
    return redirect('appointment')


def departments(request):
    departments = Department.objects.all()
    return render(request, 'departments.html', {'departments': departments})


def get_doctors(request):
    dept_id = request.GET.get('department_id')

    doctors = Doctor.objects.filter(department_id=dept_id)

    data = [
        {
            'id': d.id,
            'name': d.user.username 
        }
        for d in doctors
    ]

    return JsonResponse(data, safe=False)


# ================= ADMIN DASHBOARD =================


def admin_login(request):
    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get("username"),
            password=request.POST.get("password")
        )

        if user and user.is_staff:
            login(request, user)
            return redirect("admin_dashboard")

        messages.error(request, "Invalid admin credentials")

    return render(request, "admin_login.html")
@staff_member_required(login_url='admin_login')


@never_cache
def admin_dashboard(request):

    total_users = User.objects.filter(is_staff=False).count()
    total_doctors = Doctor.objects.count()
    total_appointments = Appointment.objects.count()
    total_departments = Department.objects.count()

    today_appointments = Appointment.objects.filter(date=date.today()).count()

    recent_appointments = Appointment.objects.select_related('doctor', 'department').order_by('-created_at')[:5]

    context = {
        "total_users": total_users,
        "total_doctors": total_doctors,
        "total_appointments": total_appointments,
        "total_departments": total_departments,
        "today_appointments": today_appointments,
        "recent_appointments": recent_appointments,
    }

    return render(request, "admin_dashboard.html", context)





def doctor_register(request):
    return render(request, "doctor_register.html")


# ---------------- PATIENT ----------------
def patient_register(request):
    if request.method == "POST":
        u = request.POST.get("username")
        e = request.POST.get("email").lower()
        p = request.POST.get("password")
        cp = request.POST.get("confirm_password")

        if p != cp:
            messages.error(request, "Passwords do not match")
            return redirect("patient_register")

        if User.objects.filter(username=u).exists():
            messages.error(request, "Username exists")
            return redirect("patient_register")

        if User.objects.filter(email=e).exists():
            messages.error(request, "Email exists")
            return redirect("patient_register")

        User.objects.create_user(username=u, email=e, password=p)
        messages.success(request, "Account created")
        return redirect("patient_login")

    return render(request, "patient_register.html")

def patient_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)


            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)

            return redirect("patient_dashboard")

        messages.error(request, "Invalid credentials")

    return render(request, "patient_login.html")



@patient_required
def patient_dashboard(request):

    appointments = Appointment.objects.filter(user=request.user)
    prescriptions = Prescription.objects.filter(
        appointment__user=request.user
    ).order_by('-created_at')

    activities = Activity.objects.filter(
        user=request.user
    ).order_by('-created_at')

   
    profile, created = PatientProfile.objects.get_or_create(user=request.user)

    context = {
        "total_appointments": appointments.count(),
        "pending_reports": appointments.filter(status="Pending").count(),
        "upcoming_visits": appointments.filter(date__gte=date.today()).count(),
        "activities": activities,
        "prescriptions": prescriptions,
        "profile": profile   
    }

    return render(request, "patient_dashboard.html", context)
# ---------------- DOCTOR ----------------
def doctor_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user is not None:

            # REAL CHECK (IMPORTANT)
            if Doctor.objects.filter(user=user).exists():
                login(request, user)
                return redirect("doctor_dashboard")
            else:
                messages.error(request, "This is not a doctor account")
                return redirect("doctor_login")

        messages.error(request, "Invalid credentials")

    return render(request, "doctor_login.html")


# @login_required
# def doctor_dashboard(request):
#     return render(request, "doctor_dashboard.html")


def admin_forgot_password(request):
    if request.method == "POST":
        email = request.POST.get("email").lower()

        try:
            user = User.objects.get(email=email, is_staff=True)

            otp = str(random.randint(1000, 9999))

            request.session['otp'] = otp
            request.session['email'] = email
            request.session['time'] = time.time()
            request.session['is_admin_reset'] = True

            send_mail(
                "Admin OTP Verification",
                f"Your OTP is {otp}",
                settings.EMAIL_HOST_USER,
                [email]
            )

            messages.success(request, "OTP sent to admin email")
            return redirect("admin_verify_otp")

        except User.DoesNotExist:
            messages.error(request, "Admin email not found")

    # 👇 USE EXISTING PATIENT TEMPLATE
    return render(request, "admin_forgot_password.html")


def admin_verify_otp(request):

    #  Step 1: ensure proper flow
    if not request.session.get('is_admin_reset'):
        return redirect("admin_login")

    if request.method == "POST":

        email = request.session.get('email')
        otp_session = request.session.get('otp')
        time_sent = request.session.get('time', 0)

        # Step 2: safety check
        if not email or not otp_session:
            return redirect("admin_forgot_password")

        # Step 3: OTP expiry check (5 min = 300 sec)
        if time.time() - time_sent > 300:
            messages.error(request, "OTP expired")
            return redirect("admin_forgot_password")

        # Step 4: OTP match check
        if request.POST.get("otp") == otp_session:

            # clear OTP after success (IMPORTANT)
            request.session.pop('otp', None)

            return redirect("admin_reset_password")

        messages.error(request, "Invalid OTP")

    return render(request, "admin_verify_otp.html")


def admin_reset_password(request):
    if request.method == "POST":
        p1 = request.POST.get("new_password")
        p2 = request.POST.get("confirm_password")

        if p1 != p2:
            messages.error(request, "Passwords do not match")
            return redirect("admin_reset_password")

        email = request.session.get("email")

        try:
            user = User.objects.filter(email=email, is_staff=True).first()

            if not user:
                messages.error(request, "Admin not found")
                return redirect("admin_forgot_password")
            user.set_password(p1)
            user.save()

            request.session.flush()

            messages.success(request, "Admin password updated successfully")
            return redirect("admin_login")

        except User.DoesNotExist:
            messages.error(request, "Admin not found")
            return redirect("admin_forgot_password")

    return render(request, "admin_reset_password.html")

# ---------------- DOCTOR APPOINTMENTS ----------------
@login_required
def doctor_appointments(request):

    # ADMIN CASE
    if request.user.is_staff:
        appointments = Appointment.objects.select_related(
            'doctor__user', 'department'
        ).all().order_by('-date')

        return render(request, 'doctor_appointment.html', {
            'appointments': appointments,
            'is_admin': True
        })

    # DOCTOR CASE
    doctor = Doctor.objects.filter(user=request.user).first()

    if not doctor:
        messages.error(request, "⚠️ You are not authorized.")
        return redirect("home")

    appointments = Appointment.objects.select_related(
        'doctor__user', 'department'
    ).filter(
        doctor=doctor
    ).order_by('-date')

    return render(request, 'doctor_appointment.html', {
        'appointments': appointments,
        'is_admin': False
    })


@login_required
def accept_appointment(request, id):
    appointment = get_object_or_404(Appointment, id=id)
    appointment.status = 'Accepted'
    appointment.save()
    return redirect('doctor_appointments')


@login_required
def reject_appointment(request, id):
    appointment = get_object_or_404(Appointment, id=id)
    appointment.status = 'Rejected'
    appointment.save()
    return redirect('doctor_appointments')


@login_required
def view_appointment(request, id):
    appointment = get_object_or_404(Appointment, id=id)
    return render(request, 'view_appointment.html', {'appointment': appointment})


# ---------------- OTP SYSTEM ----------------
def forgot_password(request):

    if request.method == "POST":
        email = request.POST.get("email")

        if email:
            email = email.lower()

        try:
            User.objects.get(email=email)

            otp = str(random.randint(1000, 9999))

            request.session['otp'] = otp
            request.session['email'] = email
            request.session['time'] = time.time()

            send_mail(
                "OTP",
                f"Your OTP is {otp}",
                settings.EMAIL_HOST_USER,
                [email],
            )

            messages.success(request, "OTP sent")
            return redirect("verify_otp")

        except:
            messages.error(request, "Email not found")

    return render(request, "forgot_password.html")

    otp = str(random.randint(1000, 9999))

    request.session['otp'] = otp
    request.session['email'] = email
    request.session['time'] = time.time()
    request.session['is_admin_reset'] = True

    send_mail(
        "Admin OTP Verification",
        f"Your OTP is {otp}",
        settings.EMAIL_HOST_USER,
        [email]
    )

    messages.success(request, "OTP sent to admin email")
    return redirect("admin_verify_otp")


def verify_otp(request):
    if request.method == "POST":
        if time.time() - request.session.get('time', 0) > 300:
            messages.error(request, "OTP expired")
            return redirect("forgot_password")

        if request.POST.get("otp") == request.session.get("otp"):
            return redirect("reset_password")

        messages.error(request, "Invalid OTP")

    return render(request, "verify_otp.html")


def reset_password(request):
    if request.method == "POST":
        p1 = request.POST.get("new_password")
        p2 = request.POST.get("confirm_password")

        if p1 != p2:
            messages.error(request, "Passwords do not match")
            return redirect("reset_password")

        user = User.objects.get(email=request.session.get("email"))
        user.set_password(p1)
        user.save()

        request.session.flush()

        messages.success(request, "Password updated")
        return redirect("patient_login")

    return render(request, "reset_password.html")


# ---------------- BOOK APPOINTMENT ----------------


@patient_required
def book_appointment(request):

    if request.method == "POST":

        doctor = Doctor.objects.get(id=request.POST.get('doctor'))
        department = Department.objects.get(id=request.POST.get('department'))
        date = request.POST.get('date')
        time = request.POST.get('time')

        #  duplicate check (INSIDE POST)
        if Appointment.objects.filter(
            doctor=doctor,
            date=date,
            time=time,
            user=request.user
        ).exists():
            messages.error(request, "⚠️ You have already booked this slot.")
            return redirect("appointment")

        # create appointment
        appointment = Appointment.objects.create(
            user=request.user,
            patient_name=request.POST.get('name'),
            email=request.POST.get('email'),
            phone=request.POST.get('phone'),
            department=department,
            doctor=doctor,
            date=date,
            time=time,
            symptoms=request.POST.get('problem'),
            status='Pending'
        )

        # EMAIL
        send_mail(
            subject="Appointment Booked Successfully",
            message=f"""
Hello {request.user.username},

Your appointment has been booked successfully.

Doctor: Dr. {doctor.user.username}
Department: {department.name}
Date: {appointment.date}
Time: {appointment.time}

Thank you!
""",
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[request.user.email],
            fail_silently=False,
        )

        Activity.objects.create(
            user=request.user,
            text=f"Appointment booked with Dr. {doctor.user.username}"
        )

        return redirect("booking_confirmation")

    return redirect("appointment")  # fallback

        
# ---------------- CONTACT ----------------
def contact_send(request):
    if request.method == "POST":
        send_mail(
            f"Contact from {request.POST.get('username')}",
            request.POST.get('message'),
            settings.EMAIL_HOST_USER,
            ["yourmainemail@gmail.com"],
        )

        messages.success(request, "Message sent successfully!")
        return redirect("contact")


# ---------------- LOGOUT ----------------
def patient_logout(request):
    logout(request)
    request.session.flush()
    return redirect("patient_login")


# ---------------- PROFILE ----------------


@patient_required
def patient_profile(request):

    profile, created = PatientProfile.objects.get_or_create(user=request.user)

    # 🔥 QR CODE GENERATE
    data = f"User: {request.user.username}, Email: {request.user.email}"

    qr = qrcode.make(data)

    buffer = io.BytesIO()
    qr.save(buffer, format="PNG")

    qr_code = base64.b64encode(buffer.getvalue()).decode()

    # 🔥 UPDATE PROFILE
    if request.method == "POST":
        profile.phone = request.POST.get("phone")
        profile.address = request.POST.get("address")

        if request.FILES.get("profile_pic"):
            profile.profile_pic = request.FILES.get("profile_pic")

        profile.save()
        messages.success(request, "Profile updated successfully")
        return redirect("patient_profile")

    return render(request, "patient_profile.html", {
        "profile": profile,
        "qr_code": qr_code   
    })

@patient_required
def patient_profile_view(request, id):
    patient = get_object_or_404(User, id=id)
    return render(request, "patient_profile_view.html", {"patient": patient})


# ---------------- PATIENT ----------------
@patient_required
def patient_reports(request):

    reports = Appointment.objects.select_related(
        'doctor__user',
        'department'
    ).filter(
        user=request.user
    ).order_by('-date')

    return render(request, "patient_reports.html", {
        "reports": reports
    })


@patient_required
def patient_appointments(request):
    appointments = Appointment.objects.filter(user=request.user).order_by('-date')

    return render(request, "patient_appointments.html", {
        "appointments": appointments
    })

# ---------------- DOCTOR EXTRA ----------------


@login_required
def doctor_patients(request):

    # 🟢 ADMIN CASE
    if request.user.is_staff:
        patients = Appointment.objects.select_related(
            'doctor__user', 'department'
        ).all().order_by('-date')

        return render(request, 'doctor_patients.html', {
            'patients': patients,
            'is_admin': True
        })

    # 🔵 DOCTOR CASE
    doctor = Doctor.objects.filter(user=request.user).first()

    if not doctor:
        messages.error(request, "⚠️ You are not authorized.")
        return redirect("home")

    patients = Appointment.objects.select_related(
        'doctor__user', 'department'
    ).filter(   
        doctor=doctor
    ).order_by('-date')

    return render(request, 'doctor_patients.html', {
        'patients': patients,
        'is_admin': False
    })


@login_required
def doctor_reports(request):

    doctor = get_object_or_404(Doctor, user=request.user)

    appointments = Appointment.objects.filter(
        doctor=doctor
    )

    context = {
        'total_appointments': appointments.count(),
        'total_patients': appointments.values('user').distinct().count(),
        'pending': appointments.filter(status='Pending').count(),
        'accepted': appointments.filter(status='Accepted').count(),
        'rejected': appointments.filter(status='Rejected').count(),
    }

    return render(request, 'doctor_reports.html', context)


@login_required
def doctor_prescriptions(request):

    doctor = Doctor.objects.get(user=request.user)

    prescriptions = Prescription.objects.filter(
        appointment__doctor=doctor
    ).order_by('-created_at')

    return render(request, 'doctor_prescriptions.html', {
        'prescriptions': prescriptions
    })


@login_required
def add_prescription(request, id):
    appointment = get_object_or_404(Appointment, id=id)

    if request.method == "POST":
        Prescription.objects.create(
            appointment=appointment,
            medicines=request.POST.get('medicines'),
            notes=request.POST.get('notes')
        )

        messages.success(request, "Prescription added")
        return redirect('doctor_prescriptions')

    return render(request, 'add_prescription.html', {'appointment': appointment})


#doctor logout button logic
@login_required
@never_cache
def doctor_logout(request):
    list(get_messages(request))  # clear messages
    logout(request)
    request.session.flush()
    return redirect("doctor_login")

#booking confirmation 
def booking_confirmation(request):
    return render(request, 'booking_confirmation.html')

def floating_emergency(request):
    return render(request, 'floating_emergency.html')

def floating_contact(request):
    return render(request, 'floating_contact.html')

@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        PatientProfile.objects.create(user=instance)



# def secure_appointment(request):
#     if not request.user.is_authenticated:
#         return redirect('patient_login')
#     return redirect('appointment')