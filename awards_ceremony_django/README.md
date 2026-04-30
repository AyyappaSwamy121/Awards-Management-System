# Awards Ceremony Management System

A comprehensive Django web application for managing awards ceremonies, nominations, payments, and certificates. Built with modern web technologies and designed for scalability and ease of use.

## 🏆 Features 

### Core Functionality
- **User Management**: Registration, authentication, and profile management
- **Ceremony Management**: Create and manage awards ceremonies
- **Nomination System**: Submit, review, and manage nominations
- **Judge System**: Comprehensive scoring and evaluation platform for judges
- **Payment Processing**: Stripe integration for secure payments
- **Certificate Generation**: Automated certificate creation and verification 
- **Email Notifications**: Automated email system with templates
- **Admin Scoring System**: Direct admin scoring with comprehensive criteria
- **Automatic Judge Assignment**: Smart assignment system for paid nominations
             
### Admin Features
- **Dashboard Analytics**: Comprehensive admin dashboard with KPIs
- **Nomination Management**: Approve, reject, assign judges, and score nominations
- **Judge Management**: Assign/remove judges and monitor scoring progress
- **Admin Scoring**: Direct scoring interface with 10 comprehensive criteria
- **Bulk Operations**: Mass approve/reject and auto-assign judges
- **Export Functionality**: CSV and PDF export for nominations
- **System Management**: Backup, settings, and notification management
- **User Management**: User administration and role management
- **Payment Management**: Payment tracking and receipt generation
- **Audit Logging**: Comprehensive audit trail for all actions
 
### Judge Features
- **Judge Dashboard**: Dedicated interface for managing assigned nominations
- **Scoring System**: Interactive 0-10 scale scoring with multiple criteria
- **One-Time Evaluation**: Secure scoring with finalization to prevent modifications
- **Analytics**: Comprehensive scoring analytics and performance metrics
- **Document Review**: Access to nominee documents, photos, and supporting materials
- **Bias Detection**: Advanced bias detection and prevention system
- **Performance Tracking**: Individual judge performance metrics

### User Features
- **Nomination Submission**: Comprehensive nomination form with document upload
- **Payment Processing**: Secure payment with Stripe integration
- **Track Status**: Real-time nomination status tracking
- **Receipt Generation**: Automated PDF receipt generation
- **Profile Management**: Complete user profile and preference management
- **History Tracking**: Complete user activity and nomination history

### Technical Features
- **Responsive Design**: Mobile-friendly Bootstrap 5.3.0 interface
- **Professional Styling**: Enhanced UI with glassmorphism and gradients
- **PDF Generation**: Professional receipts and invoices using ReportLab
- **Email Templates**: Dynamic email template system
- **Security**: Role-based access control and CSRF protection
- **API Endpoints**: RESTful API for admin operations
- **Export System**: CSV and PDF export capabilities
- **Real-time Updates**: Dynamic content updates and notifications

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Git
- pip

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd awards_ceremony_django
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Setup environment**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Run migrations**
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py setup_email_templates
   ```

6. **Start development server**
   ```bash
   python manage.py runserver
   ```

Visit `http://127.0.0.1:8000` to access the application!

For detailed setup instructions, see [Quick Start Guide](QUICK_START_GUIDE.md).

## 📁 Project Structure

```
awards_ceremony_django/
├── awards_ceremony_django/     # Main project settings
├── authentication/             # User management & admin views
├── ceremonies/                 # Ceremony & category management
├── nominations/                # Nomination system
├── payments/                   # Payment processing
├── certificates/               # Certificate generation
├── api/                        # REST API endpoints
├── templates/                  # HTML templates
├── static/                     # CSS, JS, images
├── media/                      # User uploaded files
├── logs/                       # Application logs
└── manage.py                   # Django management script
```

## 🛠️ Technology Stack

- **Backend**: Django 5.2.4 (Python)
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5.3.0
- **Database**: SQLite (Development) / PostgreSQL (Production)
- **Payment**: Stripe API
- **Email**: SMTP (Gmail)
- **PDF Generation**: ReportLab
- **Charts**: Chart.js
- **Icons**: Font Awesome 6.0
- **Styling**: Custom CSS with glassmorphism effects

## 📚 Documentation

### For Developers
- **[Technical Documentation](TECHNICAL_DOCUMENTATION.md)** - Comprehensive technical overview
- **[Function Reference](FUNCTION_REFERENCE.md)** - Detailed function documentation
- **[Quick Start Guide](QUICK_START_GUIDE.md)** - Get up and running quickly
- **[Judge System Documentation](JUDGE_SYSTEM_DOCUMENTATION.md)** - Complete guide to the Judge system
- **[Judge System Implementation](JUDGE_SYSTEM_IMPLEMENTATION.md)** - Implementation details
- **[Judge Header Customization](JUDGE_HEADER_CUSTOMIZATION.md)** - Header customization guide
- **[Judge Navigation Customization](JUDGE_NAVIGATION_CUSTOMIZATION.md)** - Navigation customization

### Key Documentation Sections
- [Architecture Overview](TECHNICAL_DOCUMENTATION.md#architecture-overview)
- [Django Apps Structure](TECHNICAL_DOCUMENTATION.md#django-apps-structure)
- [API Endpoints](TECHNICAL_DOCUMENTATION.md#api-endpoints)
- [Security Features](TECHNICAL_DOCUMENTATION.md#security-features)
- [Deployment Guide](TECHNICAL_DOCUMENTATION.md#deployment-guide)

## 🎯 Key Features

### User Experience
- **Modern UI**: Beautiful, responsive interface with gradient backgrounds and glassmorphism
- **Professional Styling**: Enhanced nomination forms with improved visibility
- **Intuitive Navigation**: Easy-to-use navigation and user flows
- **Real-time Updates**: Dynamic content updates and notifications
- **Mobile Responsive**: Works seamlessly on all devices
- **Card View Options**: Table and card view for nomination management

### Admin Experience
- **Comprehensive Dashboard**: Analytics, KPIs, and visualizations
- **Admin Scoring System**: Direct scoring with 10 comprehensive criteria
- **Bulk Operations**: Mass approve/reject nominations and auto-assign judges
- **Export Functionality**: CSV and PDF export for nominations
- **Judge Management**: Assign/remove judges with workload tracking
- **System Management**: Backup, settings, and notification tools
- **Receipt Generation**: PDF receipt generation for payments
- **Audit Trail**: Complete audit logging for all actions

### Judge Experience
- **Dedicated Interface**: Professional judge dashboard
- **Comprehensive Scoring**: 10-criteria scoring system with detailed feedback
- **Performance Analytics**: Individual and comparative analytics
- **Document Access**: Full access to nominee materials
- **Bias Detection**: Advanced bias prevention system
- **Finalization System**: Secure one-time scoring with finalization

### Technical Excellence
- **Scalable Architecture**: Modular Django app structure
- **Security First**: Role-based access, CSRF protection, input validation
- **Performance Optimized**: Efficient database queries and caching
- **Maintainable Code**: Clean, well-documented codebase
- **Professional Styling**: Enhanced CSS with modern design patterns

## 🔧 Development

### Running Tests
```bash    
python manage.py test
```

### Test Scripts
- `test_admin_scoring.py` - Admin scoring functionality tests
- `test_automatic_judge_assignment.py` - Judge assignment tests
- `test_nomination_form_styling.py` - Styling improvements tests
- `test_track_status_fix.py` - Status tracking tests

### Code Style
- Follow PEP 8 for Python code
- Use meaningful variable and function names
- Add docstrings to all functions
- Include type hints where appropriate

### Contributing
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 🚀 Deployment

### Production Setup
1. Configure environment variables
2. Set up PostgreSQL database
3. Configure email settings
4. Set up Stripe production keys
5. Configure web server (Nginx/Apache)
6. Install SSL certificate

For detailed deployment instructions, see [Deployment Guide](TECHNICAL_DOCUMENTATION.md#deployment-guide).

## 🔒 Security

### Security Features
- **Authentication**: Email confirmation, password reset
- **Authorization**: Role-based access control
- **Data Protection**: Input validation, SQL injection prevention
- **Payment Security**: PCI-compliant Stripe integration
- **Session Management**: Secure session handling
- **Audit Logging**: Comprehensive audit trail

## 📊 Monitoring

### System Monitoring
- **Error Logging**: Django error logging
- **Payment Monitoring**: Stripe dashboard integration
- **Email Delivery**: Email delivery tracking
- **Performance Monitoring**: Server performance metrics
- **Audit Logging**: Complete action tracking

## 🤝 Support

### Getting Help
1. Check the [Technical Documentation](TECHNICAL_DOCUMENTATION.md)
2. Review the [Function Reference](FUNCTION_REFERENCE.md)
3. Consult the [Quick Start Guide](QUICK_START_GUIDE.md)
4. Check Django error logs
5. Contact the development team

### Common Issues
- **Email not sending**: Check SMTP configuration
- **Payment failures**: Verify Stripe keys
- **Template errors**: Check template syntax
- **Database issues**: Run migrations
- **Styling issues**: Check CSS compilation

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Django community for the excellent web framework
- Stripe for secure payment processing
- Bootstrap team for the responsive CSS framework
- ReportLab for PDF generation capabilities
- Font Awesome for the icon library

## 📞 Contact

For questions, support, or contributions:
- **Email**: [your-email@example.com]
- **GitHub**: [repository-url]
- **Documentation**: [documentation-url]

---

**Built with ❤️ by the Awards Ceremony Team** 