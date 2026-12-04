from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .roles import role_for


@never_cache
@require_http_methods(['GET', 'POST'])
def register(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    form = UserCreationForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        # Django сохраняет хеш пароля и проверяет его при следующем входе.
        user = form.save()
        login(request, user)
        return redirect('accounts:dashboard')

    return render(request, 'accounts/register.html', {'form': form})


@never_cache
@login_required
def dashboard(request):
    role = role_for(request.user)
    return redirect(f'accounts:{role.value}')


@never_cache
@login_required
def role_dashboard(request, role):
    # Проверка выполняется и при открытии кабинета по прямой ссылке.
    if role_for(request.user) != role:
        raise PermissionDenied
    return render(request, 'accounts/dashboard.html', {'role': role})
