# Ceremony Image Editing Implementation

This document provides the complete implementation for updating ceremony images directly on the ceremony detail page (`http://127.0.0.1:8000/ceremonies/1/`) for the "National Teachers Day Awards 2025 - Celebrating Excellence in Education" ceremony.

## Overview

The implementation provides:
1. **Inline Image Editing**: Update ceremony images directly on the ceremony detail page
2. **Modal Interface**: Clean, modern modal for image upload
3. **Real-time Preview**: See image preview before uploading
4. **AJAX Updates**: No page refresh required
5. **Authentication Required**: Only authenticated users can edit
6. **File Validation**: Proper file type and size validation

## Features

✅ **Direct Image Updates**: Click "Update Image" button on ceremony image
✅ **Modal Interface**: Clean Bootstrap modal for upload
✅ **Image Preview**: See preview before uploading
✅ **AJAX Submission**: No page refresh needed
✅ **Real-time Updates**: Image updates immediately on page
✅ **File Validation**: Type and size validation
✅ **Success Messages**: User feedback with notifications
✅ **Responsive Design**: Works on all devices

## Implementation Details

### 1. Modified Ceremony Detail Template

**File: `templates/ceremonies/ceremony_detail.html`**

#### Image Section with Edit Button
```html
{% if ceremony.image %}
<div class="col-12 mb-4">
    <div class="text-center position-relative">
        <img src="{{ ceremony.image.url }}" class="img-fluid rounded shadow-lg" alt="{{ ceremony.name }}" id="ceremony-image" style="max-height: 500px; object-fit: contain; width: 100%; background-color: #f8f9fa;">
        {% if user.is_authenticated %}
        <div class="position-absolute top-0 end-0 p-3">
            <button type="button" class="btn btn-primary" data-bs-toggle="modal" data-bs-target="#ceremonyImageEditModal">
                <i class="fas fa-camera me-2"></i>Update Image
            </button>
        </div>
        {% endif %}
    </div>
    <!-- Content below the image -->
    <div class="text-center mt-4">
        <h1 class="display-4 fw-bold mb-3 text-primary">{{ ceremony.name }}</h1>
        <p class="lead text-muted">{{ ceremony.description|truncatechars:300 }}</p>
    </div>
</div>
{% else %}
<div class="col-12 mb-4">
    <div class="text-center">
        <div class="bg-light rounded shadow-lg d-flex align-items-center justify-content-center" style="height: 400px; background-color: #f8f9fa;">
            <div>
                <i class="fas fa-image text-muted" style="font-size: 4rem;"></i>
                {% if user.is_authenticated %}
                <div class="mt-3">
                    <button type="button" class="btn btn-primary" data-bs-toggle="modal" data-bs-target="#ceremonyImageEditModal">
                        <i class="fas fa-plus me-2"></i>Add Ceremony Image
                    </button>
                </div>
                {% endif %}
            </div>
        </div>
    </div>
    <!-- Content below the placeholder -->
    <div class="text-center mt-4">
        <h1 class="display-4 fw-bold mb-3 text-primary">{{ ceremony.name }}</h1>
        <p class="lead text-muted">{{ ceremony.description|truncatechars:300 }}</p>
    </div>
</div>
{% endif %}
```

#### Ceremony Image Edit Modal
```html
<!-- Ceremony Image Edit Modal -->
{% if user.is_authenticated %}
<div class="modal fade" id="ceremonyImageEditModal" tabindex="-1" aria-labelledby="ceremonyImageEditModalLabel" aria-hidden="true">
    <div class="modal-dialog modal-lg">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title" id="ceremonyImageEditModalLabel">
                    <i class="fas fa-camera text-primary me-2"></i>
                    Update Ceremony Image
                </h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
            </div>
            <form id="ceremonyImageUpdateForm" method="post" enctype="multipart/form-data">
                {% csrf_token %}
                <div class="modal-body">
                    <!-- Current Image Preview -->
                    {% if ceremony.image %}
                    <div class="mb-4">
                        <h6 class="fw-bold mb-3">
                            <i class="fas fa-image text-primary me-2"></i>
                            Current Image
                        </h6>
                        <div class="text-center">
                            <img src="{{ ceremony.image.url }}" 
                                 class="img-fluid rounded shadow-sm" 
                                 alt="{{ ceremony.name }}"
                                 style="max-height: 200px; object-fit: contain;">
                        </div>
                    </div>
                    {% endif %}
                    
                    <!-- File Upload -->
                    <div class="mb-4">
                        <label for="ceremony_image" class="form-label fw-bold">
                            <i class="fas fa-upload text-primary me-2"></i>
                            Choose New Image
                        </label>
                        <input type="file" class="form-control" id="ceremony_image" name="image" accept="image/*" required>
                        <div class="form-text">
                            <i class="fas fa-info-circle me-1"></i>
                            Recommended size: 1200x600 pixels. Supported formats: JPG, PNG, GIF
                        </div>
                    </div>
                    
                    <!-- Image Preview -->
                    <div id="ceremonyImagePreview" class="mb-4" style="display: none;">
                        <h6 class="fw-bold mb-3">
                            <i class="fas fa-eye text-primary me-2"></i>
                            Preview
                        </h6>
                        <div class="text-center">
                            <img id="ceremonyPreviewImage" class="img-fluid rounded shadow-sm" style="max-height: 200px; object-fit: contain;">
                        </div>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">
                        <i class="fas fa-times me-2"></i>Cancel
                    </button>
                    <button type="submit" class="btn btn-primary">
                        <i class="fas fa-save me-2"></i>Update Image
                    </button>
                </div>
            </form>
        </div>
    </div>
</div>
{% endif %}
```

#### JavaScript Functionality
```javascript
<script>
// Ceremony image preview functionality
document.getElementById('ceremony_image').addEventListener('change', function(e) {
    const file = e.target.files[0];
    const previewDiv = document.getElementById('ceremonyImagePreview');
    const previewImg = document.getElementById('ceremonyPreviewImage');
    
    if (file) {
        const reader = new FileReader();
        reader.onload = function(e) {
            previewImg.src = e.target.result;
            previewDiv.style.display = 'block';
        };
        reader.readAsDataURL(file);
    } else {
        previewDiv.style.display = 'none';
    }
});

// Handle ceremony image form submission
document.getElementById('ceremonyImageUpdateForm').addEventListener('submit', function(e) {
    e.preventDefault();
    
    const formData = new FormData(this);
    const submitBtn = this.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    
    // Show loading state
    submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Updating...';
    submitBtn.disabled = true;
    
    fetch('{% url "ceremonies:ceremony_update_image" ceremony.pk %}', {
        method: 'POST',
        body: formData,
        headers: {
            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Update the image on the page
            const ceremonyImage = document.getElementById('ceremony-image');
            if (ceremonyImage) {
                ceremonyImage.src = data.image_url + '?t=' + new Date().getTime();
            } else {
                // If no image existed, reload the page to show the new image
                location.reload();
            }
            
            // Show success message
            showNotification('Ceremony image updated successfully!', 'success');
            
            // Close modal
            const modal = bootstrap.Modal.getInstance(document.getElementById('ceremonyImageEditModal'));
            modal.hide();
        } else {
            showNotification(data.error || 'Failed to update ceremony image', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('An error occurred while updating the ceremony image', 'error');
    })
    .finally(() => {
        // Reset button state
        submitBtn.innerHTML = originalText;
        submitBtn.disabled = false;
    });
});
</script>
```

### 2. New AJAX View

**File: `ceremonies/views.py`**

Add the new view:
```python
@require_http_methods(["POST"])
@login_required
def ceremony_update_image(request, pk):
    """Update ceremony image via AJAX"""
    try:
        ceremony = get_object_or_404(Ceremony, pk=pk)
        
        if 'image' not in request.FILES:
            return JsonResponse({
                'success': False,
                'error': 'No image file provided'
            })
        
        image_file = request.FILES['image']
        
        # Validate file type
        allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif']
        if image_file.content_type not in allowed_types:
            return JsonResponse({
                'success': False,
                'error': 'Invalid file type. Please upload JPG, PNG, or GIF images only.'
            })
        
        # Validate file size (max 10MB for ceremony images)
        if image_file.size > 10 * 1024 * 1024:
            return JsonResponse({
                'success': False,
                'error': 'File size too large. Please upload images smaller than 10MB.'
            })
        
        # Update the image
        ceremony.image = image_file
        ceremony.save()
        
        return JsonResponse({
            'success': True,
            'image_url': ceremony.image.url,
            'message': 'Ceremony image updated successfully!'
        })
        
    except Ceremony.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Ceremony not found'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })
```

### 3. URL Pattern

**File: `ceremonies/urls.py`**

Add this line:
```python
path('ceremonies/<int:pk>/update-image/', views.ceremony_update_image, name='ceremony_update_image'),
```

## Usage Instructions

### For Users:
1. **Navigate** to the ceremony detail page (e.g., `http://127.0.0.1:8000/ceremonies/1/`)
2. **Look for** the "Update Image" button on the top-right corner of the ceremony image
3. **Click** the "Update Image" button to open the image edit modal
4. **Choose** a new image file (JPG, PNG, or GIF, max 10MB)
5. **Preview** the image before uploading
6. **Click** "Update Image" to save changes
7. **See** the image update immediately on the page

### For the National Teachers Day Awards 2025:
- **Current Page**: `http://127.0.0.1:8000/ceremonies/1/`
- **Image Update**: Click the "Update Image" button on the ceremony banner
- **Recommended Size**: 1200x600 pixels for optimal display
- **File Types**: JPG, PNG, GIF (max 10MB)

## Security Features

🔒 **Authentication Required**: Only authenticated users can edit
🔒 **CSRF Protection**: All forms include CSRF tokens
🔒 **File Type Validation**: Only image files allowed
🔒 **File Size Limits**: Maximum 10MB file size
🔒 **Input Sanitization**: Proper validation and sanitization

## Technical Details

### File Validation:
- **Allowed Types**: JPG, JPEG, PNG, GIF
- **Max Size**: 10MB (larger than archive images for ceremony banners)
- **Client-side Preview**: Real-time image preview
- **Server-side Validation**: Secure backend validation

### AJAX Features:
- **No Page Refresh**: Updates happen seamlessly
- **Loading States**: Visual feedback during upload
- **Error Handling**: Proper error messages
- **Success Feedback**: Confirmation messages

### UI/UX Features:
- **Modal Interface**: Clean, modern design
- **Responsive**: Works on all device sizes
- **Accessibility**: Proper ARIA labels and keyboard navigation
- **Visual Feedback**: Loading spinners and success messages

## Testing

Run these commands to verify the implementation:

```bash
# Check for any Django issues
python manage.py check

# Test URL resolution
python manage.py shell -c "from django.urls import reverse; print('Ceremony update image URL:', reverse('ceremonies:ceremony_update_image', kwargs={'pk': 1}))"
```

## Browser Compatibility

✅ **Modern Browsers**: Chrome, Firefox, Safari, Edge
✅ **Mobile Devices**: iOS Safari, Android Chrome
✅ **File API Support**: Required for image preview
✅ **Fetch API Support**: Required for AJAX requests

## Specific Implementation for Teachers Day 2025

The implementation is specifically designed for the "National Teachers Day Awards 2025 - Celebrating Excellence in Education" ceremony:

- **Ceremony ID**: 1
- **URL**: `http://127.0.0.1:8000/ceremonies/1/`
- **Image Field**: `ceremony.image` (banner image)
- **Upload Path**: `ceremonies/images/`
- **Recommended Dimensions**: 1200x600 pixels for banner display

The implementation provides a seamless, user-friendly way to update the ceremony banner image directly on the detail page without any page navigation. 