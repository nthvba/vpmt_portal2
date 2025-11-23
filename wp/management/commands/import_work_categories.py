from django.core.management.base import BaseCommand
from django.db import transaction
from wp.models import WorkCategory
import csv


class Command(BaseCommand):
    help = 'Import work categories from CSV file'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='Path to CSV file')

    def handle(self, *args, **options):
        csv_file = options['csv_file']
        
        try:
            with open(csv_file, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                created_count = 0
                updated_count = 0
                
                with transaction.atomic():
                    for row in reader:
                        code = row.get('code')
                        name = row.get('name')
                        parent_code = row.get('parent_code')
                        description = row.get('description', '')
                        order = int(row.get('order', 0))
                        
                        if not code or not name:
                            self.stdout.write(
                                self.style.WARNING(f'Skipping row with missing code or name')
                            )
                            continue
                        
                        # Find parent if exists
                        parent = None
                        if parent_code:
                            try:
                                parent = WorkCategory.objects.get(code=parent_code)
                            except WorkCategory.DoesNotExist:
                                self.stdout.write(
                                    self.style.WARNING(f'Parent {parent_code} not found for {code}')
                                )
                        
                        # Create or update
                        category, created = WorkCategory.objects.update_or_create(
                            code=code,
                            defaults={
                                'name': name,
                                'parent': parent,
                                'description': description,
                                'order': order,
                                'is_active': True
                            }
                        )
                        
                        if created:
                            created_count += 1
                        else:
                            updated_count += 1
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Successfully imported {created_count} new categories '
                        f'and updated {updated_count} existing categories'
                    )
                )
                
        except FileNotFoundError:
            self.stdout.write(
                self.style.ERROR(f'File not found: {csv_file}')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error importing categories: {str(e)}')
            )
