#!/usr/bin/env python
"""
Script to create sample data for judge accounts
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from authentication.models import UserProfile
from nominations.models import Nomination, JuryScore
from ceremonies.models import Ceremony, Category
from django.utils import timezone
from datetime import timedelta

def check_existing_data():
    """Check what data already exists in the database"""
    print("=== Checking Existing Data ===")
    
    # Check users
    total_users = User.objects.count()
    judge_users = UserProfile.objects.filter(role='judge').count()
    admin_users = UserProfile.objects.filter(role='admin').count()
    regular_users = UserProfile.objects.filter(role='regular_user').count()
    
    print(f"Total Users: {total_users}")
    print(f"Judge Users: {judge_users}")
    print(f"Admin Users: {admin_users}")
    print(f"Regular Users: {regular_users}")
    
    # Check nominations
    total_nominations = Nomination.objects.count()
    assigned_nominations = Nomination.objects.filter(assigned_judge__isnull=False).count()
    approved_nominations = Nomination.objects.filter(status='approved').count()
    
    print(f"Total Nominations: {total_nominations}")
    print(f"Assigned Nominations: {assigned_nominations}")
    print(f"Approved Nominations: {approved_nominations}")
    
    # Check ceremonies and categories
    total_ceremonies = Ceremony.objects.count()
    active_ceremonies = Ceremony.objects.filter(is_active=True).count()
    total_categories = Category.objects.count()
    
    print(f"Total Ceremonies: {total_ceremonies}")
    print(f"Active Ceremonies: {active_ceremonies}")
    print(f"Total Categories: {total_categories}")
    
    # Check jury scores
    total_scores = JuryScore.objects.count()
    print(f"Total Jury Scores: {total_scores}")
    
    return {
        'users': total_users,
        'judges': judge_users,
        'nominations': total_nominations,
        'assigned_nominations': assigned_nominations,
        'ceremonies': total_ceremonies,
        'categories': total_categories,
        'scores': total_scores
    }

def create_sample_data():
    """Create sample data if it doesn't exist"""
    print("\n=== Creating Sample Data ===")
    
    # Create categories if they don't exist
    categories_data = [
        {'name': 'Academic Leadership', 'description': 'Leadership in academic institutions'},
        {'name': 'Teaching Excellence', 'description': 'Outstanding teaching achievements'},
        {'name': 'Research Innovation', 'description': 'Innovative research contributions'},
        {'name': 'Community Service', 'description': 'Community engagement and service'},
    ]
    
    categories = []
    for cat_data in categories_data:
        category, created = Category.objects.get_or_create(
            name=cat_data['name'],
            defaults={'description': cat_data['description'], 'is_active': True}
        )
        categories.append(category)
        if created:
            print(f"Created category: {category.name}")
    
    # Create ceremonies if they don't exist
    ceremonies_data = [
        {
            'name': 'Annual Education Awards 2024',
            'description': 'Celebrating excellence in education',
            'event_date': timezone.now() + timedelta(days=30),
            'is_active': True
        },
        {
            'name': 'Research Excellence Awards 2024',
            'description': 'Recognizing outstanding research contributions',
            'event_date': timezone.now() + timedelta(days=60),
            'is_active': True
        }
    ]
    
    ceremonies = []
    for cer_data in ceremonies_data:
        ceremony, created = Ceremony.objects.get_or_create(
            name=cer_data['name'],
            defaults=cer_data
        )
        ceremonies.append(ceremony)
        if created:
            print(f"Created ceremony: {ceremony.name}")
    
    # Create judge users if they don't exist
    judge_data = [
        {
            'username': 'judge1',
            'email': 'judge1@example.com',
            'first_name': 'Dr. Sarah',
            'last_name': 'Johnson',
            'password': 'judge123'
        },
        {
            'username': 'judge2',
            'email': 'judge2@example.com',
            'first_name': 'Prof. Michael',
            'last_name': 'Chen',
            'password': 'judge123'
        }
    ]
    
    judges = []
    for judge_info in judge_data:
        user, created = User.objects.get_or_create(
            username=judge_info['username'],
            defaults={
                'email': judge_info['email'],
                'first_name': judge_info['first_name'],
                'last_name': judge_info['last_name'],
                'is_active': True
            }
        )
        if created:
            user.set_password(judge_info['password'])
            user.save()
            print(f"Created judge user: {user.get_full_name()}")
        
        # Create or update profile
        profile, profile_created = UserProfile.objects.get_or_create(
            user=user,
            defaults={'role': 'judge'}
        )
        if profile_created:
            print(f"Created judge profile for: {user.get_full_name()}")
        
        judges.append(user)
    
    # Create regular users if they don't exist
    user_data = [
        {
            'username': 'nominee1',
            'email': 'nominee1@example.com',
            'first_name': 'Dr. Emily',
            'last_name': 'Davis',
            'password': 'nominee123'
        },
        {
            'username': 'nominee2',
            'email': 'nominee2@example.com',
            'first_name': 'Prof. Robert',
            'last_name': 'Wilson',
            'password': 'nominee123'
        },
        {
            'username': 'nominee3',
            'email': 'nominee3@example.com',
            'first_name': 'Dr. Lisa',
            'last_name': 'Brown',
            'password': 'nominee123'
        }
    ]
    
    nominees = []
    for user_info in user_data:
        user, created = User.objects.get_or_create(
            username=user_info['username'],
            defaults={
                'email': user_info['email'],
                'first_name': user_info['first_name'],
                'last_name': user_info['last_name'],
                'is_active': True
            }
        )
        if created:
            user.set_password(user_info['password'])
            user.save()
            print(f"Created nominee user: {user.get_full_name()}")
        
        # Create or update profile
        profile, profile_created = UserProfile.objects.get_or_create(
            user=user,
            defaults={'role': 'regular_user'}
        )
        if profile_created:
            print(f"Created user profile for: {user.get_full_name()}")
        
        nominees.append(user)
    
    # Create nominations if they don't exist
    nominations_data = [
        {
            'nominee': nominees[0],
            'nominator': nominees[0],  # Self-nomination
            'ceremony': ceremonies[0],
            'category': categories[0],
            'award_name': 'outstanding_leadership',
            'description': 'Dr. Emily Davis has demonstrated exceptional leadership in academic administration, successfully implementing innovative programs that have improved student outcomes and faculty satisfaction.',
            'achievements': 'Led department restructuring, increased research funding by 40%, improved student retention rates.',
            'company_name': 'University of Technology',
            'nominee_position': 'Department Head',
            'nominee_institution': 'University of Technology',
            'nominee_experience_year': 15,
            'nominee_experience_month': 6,
            'justification_statement': 'Dr. Davis has consistently shown outstanding leadership qualities, transforming her department into a model of academic excellence.',
            'status': 'approved'
        },
        {
            'nominee': nominees[1],
            'nominator': nominees[1],
            'ceremony': ceremonies[0],
            'category': categories[1],
            'award_name': 'best_teacher',
            'description': 'Prof. Robert Wilson has revolutionized teaching methods in computer science, developing innovative curricula that engage students and prepare them for industry challenges.',
            'achievements': 'Developed 5 new courses, mentored 50+ students, received 3 teaching awards.',
            'company_name': 'Tech Institute',
            'nominee_position': 'Senior Professor',
            'nominee_institution': 'Tech Institute',
            'nominee_experience_year': 12,
            'nominee_experience_month': 3,
            'justification_statement': 'Prof. Wilson\'s teaching excellence has been recognized by students, colleagues, and industry partners alike.',
            'status': 'approved'
        },
        {
            'nominee': nominees[2],
            'nominator': nominees[2],
            'ceremony': ceremonies[1],
            'category': categories[2],
            'award_name': 'excellence_research',
            'description': 'Dr. Lisa Brown has made groundbreaking contributions to renewable energy research, developing sustainable solutions for urban environments.',
            'achievements': 'Published 25+ papers, secured ₹2M in research grants, developed 3 patents.',
            'company_name': 'Green Energy Research Center',
            'nominee_position': 'Research Director',
            'nominee_institution': 'Green Energy Research Center',
            'nominee_experience_year': 18,
            'nominee_experience_month': 9,
            'justification_statement': 'Dr. Brown\'s research has had significant impact on sustainable energy development and urban planning.',
            'status': 'approved'
        }
    ]
    
    nominations = []
    for nom_data in nominations_data:
        nomination, created = Nomination.objects.get_or_create(
            nominee=nom_data['nominee'],
            ceremony=nom_data['ceremony'],
            category=nom_data['category'],
            defaults=nom_data
        )
        if created:
            print(f"Created nomination for: {nomination.nominee.get_full_name()}")
        nominations.append(nomination)
    
    # Assign judges to nominations
    for i, nomination in enumerate(nominations):
        judge = judges[i % len(judges)]
        nomination.assigned_judge = judge
        nomination.save()
        print(f"Assigned {judge.get_full_name()} to review {nomination.nominee.get_full_name()}")
    
    # Create some sample jury scores
    for i, nomination in enumerate(nominations):
        judge = judges[i % len(judges)]
        
        # Create a sample score
        criteria_scores = {
            'innovation': 8,
            'impact': 9,
            'excellence': 8,
            'leadership': 7,
            'sustainability': 6,
            'community_contribution': 8,
            'technical_skill': 9,
            'business_acumen': 7,
            'creativity': 8,
            'professionalism': 9
        }
        
        total_score = sum(criteria_scores.values()) / len(criteria_scores)
        
        score, created = JuryScore.objects.get_or_create(
            nomination=nomination,
            jury_member=judge,
            defaults={
                'criteria_scores': criteria_scores,
                'total_score': total_score,
                'comments': f'Sample review for {nomination.nominee.get_full_name()}. Strong candidate with excellent qualifications.',
                'is_final': True
            }
        )
        if created:
            print(f"Created jury score: {total_score:.1f}/10 for {nomination.nominee.get_full_name()}")
    
    print("\n=== Sample Data Creation Complete ===")

def main():
    """Main function to run the script"""
    print("Judge Data Setup Script")
    print("=" * 50)
    
    # Check existing data
    data_summary = check_existing_data()
    
    # Ask user if they want to create sample data
    if data_summary['nominations'] == 0 or data_summary['judges'] == 0:
        print("\nNo nominations or judges found. Creating sample data...")
        create_sample_data()
    else:
        print("\nData already exists. Skipping sample data creation.")
    
    # Final summary
    print("\n=== Final Data Summary ===")
    final_summary = check_existing_data()
    
    print("\nJudge Account Login Information:")
    print("Username: judge1")
    print("Password: judge123")
    print("Email: judge1@example.com")
    
    print("\nNominee Account Login Information:")
    print("Username: nominee1")
    print("Password: nominee123")
    print("Email: nominee1@example.com")

if __name__ == '__main__':
    main() 