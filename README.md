# Awards Ceremony Management System

A comprehensive Django-based web application for managing awards ceremonies, nominations, certificate generation, and payment processing.

## 🏆 Features

### Core Functionality
- **Homepage with Countdown Timer**: Dynamic countdown to ceremony events
- **Award Categories CRUD**: Complete management of award categories
- **Nomination Form Submission**: File upload support for supporting documents
- **Certificate Generation**: PDF certificates with QR code verification
- **Certificate Verification Page**: QR code and ID-based verification
- **Payment Processing**: Integrated Stripe payment gateway
- **Admin Dashboard**: Comprehensive admin interface with all model visibility
- **User Management**: Role-based access control system

### Advanced Features
- **Previous Awards Archive**: Gallery with photos and videos
- **Email Notification Templates**: Automated email triggers
- **Analytics Dashboard**: Statistics and reporting views
- **Multi-language Support**: English language support with i18n framework
- **SEO Optimization**: Meta tags, robots.txt, sitemap.xml

### Frontend
- **Responsive Design**: Bootstrap-based responsive pages
- **Modern UI/UX**: Clean and professional interface
- **Error Handling**: Custom 404 and 500 error pages
- **Interactive Elements**: JavaScript-enhanced user experience

### Backend
- **Django Framework**: Robust and scalable backend
- **RESTful API**: Django REST Framework integration
- **Database Models**: Comprehensive data modeling
- **Security Features**: CSRF protection, secure file uploads
- **Environment Configuration**: Production-ready settings

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip (Python package installer)
- Virtual environment (recommended)

### Installation

1. **Extract the project files**
   ```bash
   unzip awards_ceremony_django.zip
   cd awards_ceremony_django
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Configuration**
   ```bash
   cp .env.example .env
   # Edit .env file with your configuration
   ```

5. **Database Setup**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create Superuser**
   ```bash
   python manage.py createsuperuser
   ```

7. **Collect Static Files**
   ```bash
   python manage.py collectstatic
   ```

8. **Run Development Server**
   ```bash
   python manage.py runserver
   ```

9. **Access the Application**
   - Main Site: http://127.0.0.1:8000/
   - Admin Panel: http://127.0.0.1:8000/admin/

## 🔧 Configuration

### Environment Variables (.env)

```env
# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com

# Database (SQLite by default, configure for PostgreSQL in production)
DATABASE_URL=sqlite:///db.sqlite3

# Email Settings
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@awards.com

# Payment Gateway Settings
STRIPE_PUBLISHABLE_KEY=pk_test_your_stripe_publishable_key
STRIPE_SECRET_KEY=sk_test_your_stripe_secret_key
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret

# Security Settings (for production)
SECURE_SSL_REDIRECT=False
SECURE_BROWSER_XSS_FILTER=True
SECURE_CONTENT_TYPE_NOSNIFF=True
X_FRAME_OPTIONS=DENY
```

## 👤 Test Credentials

### Admin Access
- **Username**: admin
- **Password**: admin123
- **Email**: admin@awards.com

### Test Users
- **Username**: testuser1
- **Password**: testpass123
- **Email**: test1@example.com

## 📊 Database Schema

### Core Models
- **Ceremony**: Award ceremony events
- **Category**: Award categories with fees and sectors
- **Nomination**: Nomination submissions with file uploads
- **Certificate**: Generated certificates with QR codes
- **Payment**: Payment transactions and invoices
- **Archive**: Historical ceremony data and galleries
- **Ticket**: Event ticketing system
- **JuryScore**: Jury evaluation system

## 🔗 API Endpoints

### REST API
- **Base URL**: `/api/`
- **Ceremonies**: `/api/ceremonies/`
- **Categories**: `/api/categories/`
- **Nominations**: `/api/nominations/`
- **Certificates**: `/api/certificates/`

### Authentication
- Session-based authentication
- Token authentication available
- Permission-based access control

## 🎨 Frontend Structure

### Templates
- **Base Template**: `templates/base/base.html`
- **Homepage**: `templates/ceremonies/home.html`
- **Error Pages**: `templates/errors/404.html`, `templates/errors/500.html`

### Static Files
- **CSS**: `static/css/style.css`
- **JavaScript**: `static/js/main.js`
- **Images**: `static/images/`

## 🔒 Security Features

### Production Security
- CSRF protection enabled
- XSS filtering
- Content type sniffing protection
- Secure cookie settings
- HTTPS redirect (configurable)
- File upload validation

### File Upload Security
- File type validation
- Size limitations (10MB max)
- Secure file storage
- Virus scanning ready

## 📱 Testing

### Running Tests
```bash
python manage.py test
```

### Test Coverage
- Model validation tests
- View functionality tests
- Form validation tests
- API endpoint tests

## 🚀 Deployment

### Production Checklist
1. Set `DEBUG=False` in production
2. Configure proper database (PostgreSQL recommended)
3. Set up static file serving (nginx/Apache)
4. Configure email backend
5. Set up SSL certificates
6. Configure payment gateways
7. Set up monitoring and logging

### Docker Deployment (Optional)
```bash
# Build Docker image
docker build -t awards-ceremony .

# Run container
docker run -p 8000:8000 awards-ceremony
```

## 🛠️ Troubleshooting

### Common Issues

1. **Migration Errors**
   ```bash
   python manage.py makemigrations --empty appname
   python manage.py migrate --fake-initial
   ```

2. **Static Files Not Loading**
   ```bash
   python manage.py collectstatic --clear
   ```

3. **Permission Denied Errors**
   ```bash
   chmod +x manage.py
   ```

4. **Database Connection Issues**
   - Check database settings in `.env`
   - Ensure database server is running
   - Verify connection credentials

### Debug Mode
Enable debug mode for development:
```python
DEBUG = True
```

### Logging
Check logs in `logs/django.log` for detailed error information.

## 📞 Support

### Documentation
- Django Documentation: https://docs.djangoproject.com/
- Django REST Framework: https://www.django-rest-framework.org/

### Community
- Django Community: https://www.djangoproject.com/community/
- Stack Overflow: Tag your questions with `django`

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📋 Changelog

### Version 1.0.0
- Initial release
- Complete awards ceremony management system
- Payment integration
- Certificate generation
- Admin dashboard
- RESTful API
- Responsive frontend

---

**Built with ❤️ using Django**

