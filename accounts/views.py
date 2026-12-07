from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .roles import role_for
from .workspace import AREAS


@never_cache
@require_http_methods(['GET', 'POST'])
def register(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('accounts:dashboard')
    else:
        form = UserCreationForm()

    return render(request, 'accounts/register.html', {'form': form})


@never_cache
@login_required
def dashboard(request):
    role = role_for(request.user)
    return redirect(f'accounts:{role.value}')


@never_cache
@login_required
def role_dashboard(request, role):
    if role_for(request.user) != role:
        raise PermissionDenied
    return render(request, 'accounts/dashboard.html', {'role': role, 'areas': AREAS})
