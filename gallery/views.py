"""
Class-Based Views (CBVs) for Photo Album Management.

RBAC summary:
  - Unauthenticated users: can browse public albums/photos (read-only)
  - Authenticated users: can create albums & upload photos
  - Album owners: can edit/delete their own albums and photos
  - Staff / Admins: full access via Django admin
"""
import cloudinary.uploader

from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView, DeleteView, DetailView, FormView, ListView, TemplateView, UpdateView, View,
)

from .forms import AlbumForm, PhotoForm, RegisterForm
from .models import Album, Photo


# ─── Auth ────────────────────────────────────────────────────────────────────

class RegisterView(FormView):
    template_name = 'gallery/auth/register.html'
    form_class = RegisterForm
    success_url = reverse_lazy('album_list')

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(self.request, f"Welcome, {user.username}! Your account has been created.")
        return super().form_valid(form)

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('album_list')
        return super().dispatch(request, *args, **kwargs)


class LoginView(FormView):
    template_name = 'gallery/auth/login.html'
    form_class = AuthenticationForm
    success_url = reverse_lazy('album_list')

    def form_valid(self, form):
        user = form.get_user()
        login(self.request, user)
        messages.success(self.request, f"Welcome back, {user.username}!")
        next_url = self.request.GET.get('next')
        if next_url:
            return redirect(next_url)
        return super().form_valid(form)

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('album_list')
        return super().dispatch(request, *args, **kwargs)


class LogoutView(View):
    def post(self, request, *args, **kwargs):
        logout(request)
        messages.info(request, "You have been logged out.")
        return redirect('album_list')


# ─── Mixins ───────────────────────────────────────────────────────────────────

class OwnerOrStaffMixin(UserPassesTestMixin):
    """Allows access only to the object owner or staff users."""
    def test_func(self):
        obj = self.get_object()
        owner_field = getattr(obj, 'owner', None) or getattr(obj, 'uploader', None)
        return self.request.user == owner_field or self.request.user.is_staff


# ─── Albums ──────────────────────────────────────────────────────────────────

class AlbumListView(ListView):
    model = Album
    template_name = 'gallery/album_list.html'
    context_object_name = 'albums'
    paginate_by = 9

    def get_queryset(self):
        qs = Album.objects.select_related('owner').prefetch_related('photos')
        query = self.request.GET.get('q', '').strip()
        if query:
            qs = qs.filter(
                Q(title__icontains=query) | Q(description__icontains=query) |
                Q(owner__username__icontains=query)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['query'] = self.request.GET.get('q', '')
        return ctx


class AlbumDetailView(DetailView):
    model = Album
    template_name = 'gallery/album_detail.html'
    context_object_name = 'album'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['photos'] = self.object.photos.select_related('uploader')
        ctx['photo_form'] = PhotoForm()
        ctx['is_owner'] = (
            self.request.user.is_authenticated and
            (self.request.user == self.object.owner or self.request.user.is_staff)
        )
        return ctx


class AlbumCreateView(LoginRequiredMixin, CreateView):
    model = Album
    form_class = AlbumForm
    template_name = 'gallery/album_form.html'
    success_url = reverse_lazy('album_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, f"Album '{form.instance.title}' created successfully.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['action'] = 'Create'
        return ctx


class AlbumUpdateView(LoginRequiredMixin, OwnerOrStaffMixin, UpdateView):
    model = Album
    form_class = AlbumForm
    template_name = 'gallery/album_form.html'

    def get_success_url(self):
        return reverse_lazy('album_detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        messages.success(self.request, f"Album '{form.instance.title}' updated.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['action'] = 'Edit'
        return ctx


class AlbumDeleteView(LoginRequiredMixin, OwnerOrStaffMixin, DeleteView):
    model = Album
    template_name = 'gallery/album_confirm_delete.html'
    success_url = reverse_lazy('album_list')
    context_object_name = 'album'

    def form_valid(self, form):
        # Delete all Cloudinary images before deleting DB records
        for photo in self.object.photos.all():
            if photo.image and photo.image.public_id:
                try:
                    cloudinary.uploader.destroy(photo.image.public_id)
                except Exception as e:
                    print(f"Cloudinary delete error: {e}")
        messages.success(self.request, f"Album '{self.object.title}' and all its photos have been deleted.")
        return super().form_valid(form)


# ─── Photos ───────────────────────────────────────────────────────────────────

class PhotoCreateView(LoginRequiredMixin, CreateView):
    model = Photo
    form_class = PhotoForm
    template_name = 'gallery/photo_form.html'

    def get_album(self):
        return Album.objects.get(pk=self.kwargs['album_pk'])

    def dispatch(self, request, *args, **kwargs):
        album = self.get_album()
        # Only album owner or staff can add photos
        if request.user.is_authenticated and (request.user == album.owner or request.user.is_staff):
            return super().dispatch(request, *args, **kwargs)
        messages.error(request, "You do not have permission to add photos to this album.")
        return redirect('album_detail', pk=album.pk)

    def form_valid(self, form):
        album = self.get_album()
        form.instance.album = album
        form.instance.uploader = self.request.user
        messages.success(self.request, f"Photo '{form.instance.title}' uploaded successfully.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('album_detail', kwargs={'pk': self.kwargs['album_pk']})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['album'] = self.get_album()
        ctx['action'] = 'Upload'
        return ctx


class PhotoUpdateView(LoginRequiredMixin, OwnerOrStaffMixin, UpdateView):
    model = Photo
    form_class = PhotoForm
    template_name = 'gallery/photo_form.html'

    def get_success_url(self):
        return reverse_lazy('album_detail', kwargs={'pk': self.object.album.pk})

    def form_valid(self, form):
        messages.success(self.request, f"Photo '{form.instance.title}' updated.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['album'] = self.object.album
        ctx['action'] = 'Edit'
        return ctx


class PhotoDeleteView(LoginRequiredMixin, OwnerOrStaffMixin, DeleteView):
    model = Photo
    template_name = 'gallery/photo_confirm_delete.html'
    context_object_name = 'photo'

    def get_success_url(self):
        return reverse_lazy('album_detail', kwargs={'pk': self.object.album.pk})

    def form_valid(self, form):
        if self.object.image and self.object.image.public_id:
            try:
                cloudinary.uploader.destroy(self.object.image.public_id)
            except Exception as e:
                print(f"Cloudinary delete error: {e}")
        messages.success(self.request, f"Photo '{self.object.title}' deleted.")
        return super().form_valid(form)
