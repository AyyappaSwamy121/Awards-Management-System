# Generated manually for field updates

from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):

    dependencies = [
        ('nominations', '0007_juryscore_bias_flag_and_more'),
    ]

    operations = [
        # Remove nomination_title field
        migrations.RemoveField(
            model_name='nomination',
            name='nomination_title',
        ),
        
        # Rename nominator_type to proposer_type
        migrations.RenameField(
            model_name='nomination',
            old_name='nominator_type',
            new_name='proposer_type',
        ),
        
        # Rename nominator fields to proposer fields
        migrations.RenameField(
            model_name='nomination',
            old_name='nominator_prefix',
            new_name='proposer_prefix',
        ),
        migrations.RenameField(
            model_name='nomination',
            old_name='nominator_full_name',
            new_name='proposer_full_name',
        ),
        migrations.RenameField(
            model_name='nomination',
            old_name='nominator_position',
            new_name='proposer_position',
        ),
        migrations.RenameField(
            model_name='nomination',
            old_name='nominator_institution',
            new_name='proposer_institution',
        ),
        migrations.RenameField(
            model_name='nomination',
            old_name='nominator_mobile',
            new_name='proposer_whatsapp',
        ),
        migrations.RenameField(
            model_name='nomination',
            old_name='nominator_email',
            new_name='proposer_email',
        ),
        
        # Update field properties
        migrations.AlterField(
            model_name='nomination',
            name='proposer_type',
            field=models.CharField(
                blank=True,
                choices=[
                    ('institutional', 'Institutional Nomination'),
                    ('self_nomination', 'Self-Nomination'),
                    ('external', 'External Nomination'),
                ],
                max_length=50,
                verbose_name='Proposer of the Award'
            ),
        ),
        migrations.AlterField(
            model_name='nomination',
            name='award_name',
            field=models.CharField(
                blank=True,
                choices=[
                    ('outstanding_leadership', 'Outstanding Leadership Legacy Award'),
                    ('lifetime_achievement', 'Lifetime Achievement Award for Academic Leadership'),
                    ('best_principal', 'Best Principal / Director / Leadership Award'),
                    ('best_teacher', 'Best Teacher of the Year – Excellence in Teaching'),
                    ('best_mentor', 'Best Mentor Award for Outstanding Contribution to Student Success'),
                    ('excellence_leadership', 'Excellence in Leadership and Professional Development'),
                    ('outstanding_liaison', 'Outstanding Liaison in Community Engagement'),
                    ('excellence_research', 'Excellence in Research Contribution'),
                    ('innovative_curriculum', 'Innovative Curriculum Developer Award'),
                    ('excellence_engagement', 'Excellence in Student Engagement'),
                    ('best_teacher_technical', 'Best Teacher in Technical Training / Vocational Training'),
                    ('excellence_placement', 'Excellence in Student Placement and Career Development'),
                    ('best_innovative_pedagogy', 'Best Innovative Pedagogy'),
                ],
                max_length=100,
                verbose_name='Award Name'
            ),
        ),
        migrations.AlterField(
            model_name='nomination',
            name='proposer_prefix',
            field=models.CharField(
                blank=True,
                choices=[
                    ('dr', 'Dr'),
                    ('shri', 'Shri'),
                    ('smt', 'Smt'),
                    ('other', 'Other'),
                ],
                max_length=10,
                verbose_name='Prefix'
            ),
        ),
        migrations.AlterField(
            model_name='nomination',
            name='proposer_full_name',
            field=models.CharField(blank=True, max_length=200, verbose_name='Full Name'),
        ),
        migrations.AlterField(
            model_name='nomination',
            name='proposer_position',
            field=models.CharField(blank=True, max_length=200, verbose_name='Position & Department'),
        ),
        migrations.AlterField(
            model_name='nomination',
            name='proposer_institution',
            field=models.CharField(blank=True, max_length=200, verbose_name='Institution / Organization Name'),
        ),
        migrations.AlterField(
            model_name='nomination',
            name='proposer_whatsapp',
            field=models.CharField(
                blank=True,
                max_length=15,
                verbose_name='WhatsApp Number',
                validators=[
                    django.core.validators.RegexValidator(
                        regex=r'^\d{10}$',
                        message='WhatsApp number must be exactly 10 digits.'
                    )
                ]
            ),
        ),
        migrations.AlterField(
            model_name='nomination',
            name='proposer_email',
            field=models.EmailField(blank=True, verbose_name='Contact Email'),
        ),
        
        # Update nominee mobile field
        migrations.AlterField(
            model_name='nomination',
            name='nominee_mobile',
            field=models.CharField(
                blank=True,
                max_length=15,
                verbose_name='WhatsApp Number',
                validators=[
                    django.core.validators.RegexValidator(
                        regex=r'^\d{10}$',
                        message='WhatsApp number must be exactly 10 digits.'
                    )
                ]
            ),
        ),
        
        # Remove old experience field and add new date fields
        migrations.RemoveField(
            model_name='nomination',
            name='nominee_experience',
        ),
        migrations.AddField(
            model_name='nomination',
            name='nominee_experience_year',
            field=models.PositiveIntegerField(blank=True, help_text='Year', null=True),
        ),
        migrations.AddField(
            model_name='nomination',
            name='nominee_experience_month',
            field=models.PositiveIntegerField(
                blank=True,
                choices=[
                    (1, 'January'),
                    (2, 'February'),
                    (3, 'March'),
                    (4, 'April'),
                    (5, 'May'),
                    (6, 'June'),
                    (7, 'July'),
                    (8, 'August'),
                    (9, 'September'),
                    (10, 'October'),
                    (11, 'November'),
                    (12, 'December'),
                ],
                help_text='Month',
                null=True
            ),
        ),
        
        # Update state choices
        migrations.AlterField(
            model_name='nomination',
            name='nominee_state',
            field=models.CharField(
                blank=True,
                choices=[
                    ('andhra_pradesh', 'Andhra Pradesh'),
                    ('arunachal_pradesh', 'Arunachal Pradesh'),
                    ('assam', 'Assam'),
                    ('bihar', 'Bihar'),
                    ('chhattisgarh', 'Chhattisgarh'),
                    ('goa', 'Goa'),
                    ('gujarat', 'Gujarat'),
                    ('haryana', 'Haryana'),
                    ('himachal_pradesh', 'Himachal Pradesh'),
                    ('jharkhand', 'Jharkhand'),
                    ('karnataka', 'Karnataka'),
                    ('kerala', 'Kerala'),
                    ('madhya_pradesh', 'Madhya Pradesh'),
                    ('maharashtra', 'Maharashtra'),
                    ('manipur', 'Manipur'),
                    ('meghalaya', 'Meghalaya'),
                    ('mizoram', 'Mizoram'),
                    ('nagaland', 'Nagaland'),
                    ('odisha', 'Odisha'),
                    ('punjab', 'Punjab'),
                    ('rajasthan', 'Rajasthan'),
                    ('sikkim', 'Sikkim'),
                    ('tamil_nadu', 'Tamil Nadu'),
                    ('telangana', 'Telangana'),
                    ('tripura', 'Tripura'),
                    ('uttar_pradesh', 'Uttar Pradesh'),
                    ('uttarakhand', 'Uttarakhand'),
                    ('west_bengal', 'West Bengal'),
                    ('delhi', 'Delhi'),
                    ('jammu_kashmir', 'Jammu and Kashmir'),
                    ('ladakh', 'Ladakh'),
                    ('puducherry', 'Puducherry'),
                    ('chandigarh', 'Chandigarh'),
                    ('dadra_nagar_haveli', 'Dadra and Nagar Haveli'),
                    ('daman_diu', 'Daman and Diu'),
                    ('lakshadweep', 'Lakshadweep'),
                    ('andaman_nicobar', 'Andaman and Nicobar Islands'),
                    ('other', 'Other'),
                ],
                max_length=50
            ),
        ),
        
        # Update justification statement help text
        migrations.AlterField(
            model_name='nomination',
            name='justification_statement',
            field=models.TextField(
                blank=True,
                help_text='Please describe why the nominee deserves the award. Highlight achievements, contributions, and impact. Minimum: 500 words.'
            ),
        ),
    ] 