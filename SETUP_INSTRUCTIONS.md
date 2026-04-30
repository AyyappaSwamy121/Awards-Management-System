# Setup Instructions - Awards Ceremony Management System

## 📋 Prerequisites

Before setting up the Awards Ceremony Management System, ensure you have the following installed:

- **Python 3.8 or higher**
- **pip** (Python package installer)
- **Git** (for version control)
- **Virtual environment** (recommended)

## 🔧 Step-by-Step Setup

### 1. Project Extraction and Navigation

```bash
# Extract the ZIP file
unzip awards_ceremony_django.zip

# Navigate to the project directory
cd awards_ceremony_django
```

### 2. Virtual Environment Setup

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### 3. Dependencies Installation

```bash
# Install required packages
pip install -r requirements.txt

# If requirements.txt is missing, install manually:
pip install Django djangorestframework django-cors-headers pillow reportlab weasyprint celery redis stripe python-dotenv qrcode[pil]
```

### 4. Environment Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit the .env file with your settings
nano .env  # or use your preferred editor
```

**Required .env Configuration:**
```env
SECRET_KEY=your-unique-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0

# Email Configuration (for notifications)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# Payment Gateway (Stripe)
STRIPE_PUBLISHABLE_KEY=pk_test_your_key
STRIPE_SECRET_KEY=sk_test_your_key
```

### 5. Database Setup

```bash
# Create database migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Create superuser account
python manage.py createsuperuser
```

**Superuser Creation:**
- Username: admin
- Email: admin@awards.com
- Password: admin123 (or your preferred password)

### 6. Static Files Configuration

```bash
# Collect static files
python manage.py collectstatic --noinput
```

### 7. Test Data Creation (Optional)

```bash
# Load sample data
python manage.py shell
```

Then run the following Python code:
```python
from django.contrib.auth.models import User
from ceremonies.models import Ceremony, Category
from nominations.models import Nomination
from datetime import datetime, timedelta
from django.utils import timezone

# Create test ceremony
ceremony = Ceremony.objects.create(
    name="Annual Excellence Awards 2024",
    description="Celebrating outstanding achievements",
    event_date=timezone.now() + timedelta(days=30),
    venue="Grand Convention Center",
    nomination_start_date=timezone.now() - timedelta(days=10),
    nomination_end_date=timezone.now() + timedelta(days=20),
    jury_start_date=timezone.now() + timedelta(days=21),
    jury_end_date=timezone.now() + timedelta(days=28),
    is_active=True
)

# Create test category
category = Category.objects.create(
    name="Innovation Excellence",
    description="Recognizing groundbreaking innovations",
    nomination_fee=100.00,
    sector="Technology",
    is_active=True
)

print("Test data created successfully!")
exit()
```

### 8. Server Launch

```bash
# Start development server
python manage.py runserver 0.0.0.0:8000
```

### 9. Access the Application

Open your web browser and navigate to:
- **Main Website**: http://127.0.0.1:8000/
- **Admin Panel**: http://127.0.0.1:8000/admin/

## 🔐 Login Credentials

### Admin Access
- **URL**: http://127.0.0.1:8000/admin/
- **Username**: admin
- **Password**: admin123 (or what you set during superuser creation)

### Test User Access
- **Username**: testuser1
- **Password**: testpass123
- **Email**: test1@example.com

## 🧪 Testing the System

### 1. Homepage Test
- Visit http://127.0.0.1:8000/
- Verify countdown timer is working
- Check responsive design on different screen sizes

### 2. Admin Panel Test
- Login to admin panel
- Navigate through different models
- Create a new ceremony or category
- Upload test files for nominations

### 3. Certificate Verification Test
- Go to http://127.0.0.1:8000/certificates/verify/
- Test with a sample certificate ID
- Verify QR code functionality

### 4. API Endpoints Test
- Visit http://127.0.0.1:8000/api/
- Test REST API endpoints
- Verify JSON responses

## 🚨 Troubleshooting

### Common Issues and Solutions

#### 1. Migration Errors
```bash
# Reset migrations (if needed)
python manage.py migrate --fake-initial

# Or create new migrations
python manage.py makemigrations --empty appname
```

#### 2. Static Files Not Loading
```bash
# Clear and recollect static files
python manage.py collectstatic --clear --noinput
```

#### 3. Permission Errors
```bash
# Make manage.py executable
chmod +x manage.py

# Fix file permissions
chmod -R 755 media/
chmod -R 755 static/
```

#### 4. Database Connection Issues
- Check `.env` file configuration
- Ensure database file permissions
- Verify SQLite database creation

#### 5. Import Errors
```bash
# Reinstall dependencies
pip uninstall -r requirements.txt -y
pip install -r requirements.txt
```

#### 6. Port Already in Use
```bash
# Use different port
python manage.py runserver 8001

# Or kill existing process
sudo lsof -t -i tcp:8000 | xargs kill -9
```

## 🔧 Advanced Configuration

### Email Setup (Gmail)
1. Enable 2-factor authentication on Gmail
2. Generate app-specific password
3. Update `.env` with credentials:
```env
EMAIL_HOST_USER=your-gmail@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

### Payment Gateway Setup (Stripe)
1. Create Stripe account
2. Get test API keys
3. Update `.env`:
```env
STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_SECRET_KEY=sk_test_...
```

### Production Deployment
1. Set `DEBUG=False` in `.env`
2. Configure proper database (PostgreSQL)
3. Set up web server (nginx/Apache)
4. Configure SSL certificates
5. Set up monitoring

## 📊 Database Management

### Backup Database
```bash
# SQLite backup
cp db.sqlite3 backup_$(date +%Y%m%d_%H%M%S).sqlite3
```

### Reset Database
```bash
# Delete database and migrations
rm db.sqlite3
find . -path "*/migrations/*.py" -not -name "__init__.py" -delete
find . -path "*/migrations/*.pyc" -delete

# Recreate database
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

## 🔍 Monitoring and Logs

### View Logs
```bash
# Django logs
tail -f logs/django.log

# Server logs
python manage.py runserver --verbosity=2
```

### Debug Mode
Enable detailed error pages by setting:
```env
DEBUG=True
```

## 📞 Support

If you encounter any issues:

1. Check the troubleshooting section above
2. Review Django documentation
3. Check project logs for detailed error messages
4. Ensure all dependencies are correctly installed
5. Verify environment configuration

## ✅ Verification Checklist

- [ ] Python 3.8+ installed
- [ ] Virtual environment activated
- [ ] Dependencies installed successfully
- [ ] Environment variables configured
- [ ] Database migrations applied
- [ ] Superuser created
- [ ] Static files collected
- [ ] Development server running
- [ ] Homepage accessible
- [ ] Admin panel accessible
- [ ] Test data created (optional)

**Congratulations! Your Awards Ceremony Management System is now ready to use!** 🎉

