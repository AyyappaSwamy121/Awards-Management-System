# Archive Edit Functionality Implementation

This document provides complete code snippets for implementing an edit option for Archive records in the most proficient Django way.

## Overview

The implementation includes:
1. ModelForm for Archive (fields: title, description, featured_image)
2. UpdateView using Django generic UpdateView
3. URL pattern for editing an archive (`/archives/<int:pk>/edit/`)
4. Template (`archive_edit.html`) with Bootstrap-styled form
5. Edit button in `archive_detail.html` (only shows for authenticated users)
6. Proper redirect to detail page after saving

## 1. ModelForm for Archive

**File: `ceremonies/forms.py`**

```python
from django import forms
from nominations.models import Archive


class ArchiveModelForm(forms.ModelForm):
    """ModelForm for editing Archive records"""
    
    class Meta:
        model = Archive
        fields = ['title', 'description', 'featured_image']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter archive title'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Enter archive description'
            }),
            'featured_image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add help text for the featured image
        self.fields['featured_image'].help_text = 'Upload a new image to replace the current one. Recommended size: 800x600 pixels.'
        self.fields['featured_image'].required = False
```

## 2. UpdateView Implementation

**File: `ceremonies/views.py`**

Add these imports at the top:
```python
from django.views.generic import ListView, DetailView, TemplateView, CreateView, UpdateView
from django.urls import reverse
from .forms import TicketPurchaseForm, ContactForm, ArchiveModelForm
```

Add this view class after the `ArchiveDetailView`:
```python
class ArchiveUpdateView(LoginRequiredMixin, UpdateView):
    model = Archive
    form_class = ArchiveModelForm
    template_name = 'ceremonies/archive_edit.html'
    context_object_name = 'archive'
    
    def get_queryset(self):
        return Archive.objects.filter(is_published=True)
    
    def get_success_url(self):
        return reverse('ceremonies:archive_detail', kwargs={'pk': self.object.pk})
    
    def form_valid(self, form):
        messages.success(self.request, 'Archive updated successfully!')
        return super().form_valid(form)
```

## 3. URL Pattern

**File: `ceremonies/urls.py`**

Add this line in the `urlpatterns` list after the archive detail URL:
```python
path('archives/<int:pk>/edit/', views.ArchiveUpdateView.as_view(), name='archive_edit'),
```

## 4. Edit Template

**File: `templates/ceremonies/archive_edit.html`**

```html
{% extends 'base/base.html' %}
{% load static %}

{% block title %}Edit {{ archive.title }} - Awards Ceremony Management System{% endblock %}

{% block description %}Edit archive details and featured image{% endblock %}

{% block content %}
<div class="container py-5">
    <div class="row justify-content-center">
        <div class="col-lg-8">
            <!-- Header -->
            <div class="text-center mb-5">
                <h1 class="display-5 fw-bold mb-3">
                    <i class="fas fa-edit text-primary me-3"></i>
                    Edit Archive
                </h1>
                <p class="lead text-muted">
                    Update the archive details and featured image for "{{ archive.title }}"
                </p>
            </div>

            <!-- Current Image Preview -->
            {% if archive.featured_image %}
            <div class="card border-0 shadow-sm mb-4">
                <div class="card-body">
                    <h5 class="card-title">
                        <i class="fas fa-image text-primary me-2"></i>
                        Current Featured Image
                    </h5>
                    <div class="text-center">
                        <img src="{{ archive.featured_image.url }}" 
                             class="img-fluid rounded shadow-sm" 
                             alt="{{ archive.title }}"
                             style="max-height: 300px; object-fit: cover;">
                        <p class="text-muted mt-2 mb-0">
                            <small>Current image will be replaced if you upload a new one</small>
                        </p>
                    </div>
                </div>
            </div>
            {% endif %}

            <!-- Edit Form -->
            <div class="card border-0 shadow-sm">
                <div class="card-body p-4">
                    <form method="post" enctype="multipart/form-data" novalidate>
                        {% csrf_token %}
                        
                        <!-- Title Field -->
                        <div class="mb-4">
                            <label for="{{ form.title.id_for_label }}" class="form-label fw-bold">
                                <i class="fas fa-heading text-primary me-2"></i>
                                Archive Title
                            </label>
                            {{ form.title }}
                            {% if form.title.errors %}
                            <div class="invalid-feedback d-block">
                                {% for error in form.title.errors %}
                                <i class="fas fa-exclamation-triangle me-1"></i>{{ error }}
                                {% endfor %}
                            </div>
                            {% endif %}
                            {% if form.title.help_text %}
                            <div class="form-text">{{ form.title.help_text }}</div>
                            {% endif %}
                        </div>

                        <!-- Description Field -->
                        <div class="mb-4">
                            <label for="{{ form.description.id_for_label }}" class="form-label fw-bold">
                                <i class="fas fa-align-left text-primary me-2"></i>
                                Description
                            </label>
                            {{ form.description }}
                            {% if form.description.errors %}
                            <div class="invalid-feedback d-block">
                                {% for error in form.description.errors %}
                                <i class="fas fa-exclamation-triangle me-1"></i>{{ error }}
                                {% endfor %}
                            </div>
                            {% endif %}
                            {% if form.description.help_text %}
                            <div class="form-text">{{ form.description.help_text }}</div>
                            {% endif %}
                        </div>

                        <!-- Featured Image Field -->
                        <div class="mb-4">
                            <label for="{{ form.featured_image.id_for_label }}" class="form-label fw-bold">
                                <i class="fas fa-upload text-primary me-2"></i>
                                Featured Image
                            </label>
                            <div class="input-group">
                                {{ form.featured_image }}
                            </div>
                            {% if form.featured_image.errors %}
                            <div class="invalid-feedback d-block">
                                {% for error in form.featured_image.errors %}
                                <i class="fas fa-exclamation-triangle me-1"></i>{{ error }}
                                {% endfor %}
                            </div>
                            {% endif %}
                            {% if form.featured_image.help_text %}
                            <div class="form-text">
                                <i class="fas fa-info-circle me-1"></i>
                                {{ form.featured_image.help_text }}
                            </div>
                            {% endif %}
                        </div>

                        <!-- Form Actions -->
                        <div class="d-flex justify-content-between align-items-center pt-3 border-top">
                            <a href="{% url 'ceremonies:archive_detail' archive.pk %}" 
                               class="btn btn-outline-secondary">
                                <i class="fas fa-times me-2"></i>Cancel
                            </a>
                            <button type="submit" class="btn btn-primary">
                                <i class="fas fa-save me-2"></i>Save Changes
                            </button>
                        </div>
                    </form>
                </div>
            </div>

            <!-- Archive Information -->
            <div class="card border-0 shadow-sm mt-4">
                <div class="card-body">
                    <h5 class="card-title">
                        <i class="fas fa-info-circle text-primary me-2"></i>
                        Archive Information
                    </h5>
                    <div class="row">
                        <div class="col-md-6">
                            <p class="mb-2">
                                <strong>Created:</strong> {{ archive.created_at|date:"F d, Y" }}
                            </p>
                            <p class="mb-2">
                                <strong>Last Updated:</strong> {{ archive.updated_at|date:"F d, Y" }}
                            </p>
                        </div>
                        <div class="col-md-6">
                            {% if archive.ceremony %}
                            <p class="mb-2">
                                <strong>Ceremony:</strong> {{ archive.ceremony.name }}
                            </p>
                            {% endif %}
                            <p class="mb-2">
                                <strong>Status:</strong> 
                                <span class="badge bg-success">Published</span>
                            </p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}

{% block extra_js %}
<script>
// Preview image before upload
document.getElementById('{{ form.featured_image.id_for_label }}').addEventListener('change', function(e) {
    const file = e.target.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = function(e) {
            // Create preview element
            let preview = document.getElementById('image-preview');
            if (!preview) {
                preview = document.createElement('div');
                preview.id = 'image-preview';
                preview.className = 'mt-3 text-center';
                document.getElementById('{{ form.featured_image.id_for_label }}').parentNode.appendChild(preview);
            }
            preview.innerHTML = `
                <div class="alert alert-info">
                    <i class="fas fa-eye me-2"></i>
                    <strong>Preview:</strong>
                    <img src="${e.target.result}" class="img-fluid rounded mt-2" style="max-height: 200px;">
                </div>
            `;
        };
        reader.readAsDataURL(file);
    }
});
</script>
{% endblock %}
```

## 5. Edit Button in Detail Template

**File: `templates/ceremonies/archive_detail.html`**

Replace the archive header section with:
```html
<!-- Archive Header -->
<div class="row mb-5">
    <div class="col-lg-8">
        <div class="d-flex justify-content-between align-items-start mb-3">
            <h1 class="display-5 fw-bold mb-0">{{ archive.title }}</h1>
            {% if user.is_authenticated %}
            <a href="{% url 'ceremonies:archive_edit' archive.pk %}" class="btn btn-primary">
                <i class="fas fa-edit me-2"></i>Edit Archive
            </a>
            {% endif %}
        </div>
        <p class="lead text-muted">{{ archive.description }}</p>
        
        <div class="d-flex align-items-center mb-4">
            <i class="fas fa-calendar text-primary me-3"></i>
            <span class="text-muted">{{ archive.created_at|date:"F d, Y" }}</span>
            
            {% if archive.ceremony %}
            <span class="badge bg-primary ms-3">{{ archive.ceremony.name }}</span>
            {% endif %}
        </div>
    </div>
    
    <div class="col-lg-4">
        {% if archive.featured_image %}
        <img src="{{ archive.featured_image.url }}" class="img-fluid rounded shadow" alt="{{ archive.title }}">
        {% endif %}
    </div>
</div>
```

## Features Implemented

1. **Authentication Required**: Only authenticated users can access the edit page
2. **Bootstrap Styling**: Modern, responsive form design
3. **Image Preview**: Shows current image and preview of new uploads
4. **Form Validation**: Proper error handling and display
5. **Success Messages**: User feedback after successful updates
6. **Proper Redirects**: Returns to detail page after saving
7. **File Upload**: Supports image upload with proper enctype
8. **Responsive Design**: Works on all device sizes

## Usage

1. Navigate to any archive detail page (e.g., `/archives/1/`)
2. If authenticated, you'll see an "Edit Archive" button
3. Click the button to go to the edit form
4. Update title, description, and/or upload a new featured image
5. Click "Save Changes" to update the archive
6. You'll be redirected back to the detail page with the updated content

## URL Structure

- **Detail Page**: `/archives/<int:pk>/`
- **Edit Page**: `/archives/<int:pk>/edit/`

## Security Features

- `LoginRequiredMixin` ensures only authenticated users can edit
- CSRF protection on all forms
- File type validation for images
- Proper queryset filtering to only show published archives

## Testing

Run these commands to verify the implementation:

```bash
# Check for any Django issues
python manage.py check

# Test URL resolution
python manage.py shell -c "from django.urls import reverse; print('Archive edit URL:', reverse('ceremonies:archive_edit', kwargs={'pk': 1}))"
```

The implementation follows Django best practices and provides a complete, production-ready solution for editing Archive records. 