import json
import os
import tempfile

from django.conf import settings
from django.core.files.storage import default_storage, FileSystemStorage
from django.core.management.base import BaseCommand
from django.core.management import call_command

from wagtail.models import Locale, Site, Page


class Command(BaseCommand):
    def _copy_files(self, local_storage, path):
        """
        Recursively copy files from local_storage to default_storage. Used
        to automatically bootstrap the media directory (both locally and on
        cloud providers) with the images linked from the initial data (and
        included in MEDIA_ROOT).
        """
        directories, file_names = local_storage.listdir(path)
        for directory in directories:
            self._copy_files(local_storage, path + directory + '/')
        for file_name in file_names:
            with local_storage.open(path + file_name) as file_:
                default_storage.save(path + file_name, file_)

    def handle(self, **options):
        fixtures_dir = os.path.join(settings.PROJECT_DIR, 'base', 'fixtures')
        fixture_file = os.path.join(fixtures_dir, 'bakerydemo.json')

        print("Copying media files to configured storage...")
        local_storage = FileSystemStorage(os.path.join(fixtures_dir, 'media'))
        self._copy_files(local_storage, '')  # file storage paths are relative

        # Wagtail creates default Site and Page instances during install, but we already have
        # them in the data load. Remove the auto-generated ones.
        if Site.objects.filter(hostname='localhost').exists():
            Site.objects.get(hostname='localhost').delete()
        if Page.objects.filter(title='Welcome to your new Wagtail site!').exists():
            Page.objects.get(title='Welcome to your new Wagtail site!').delete()

        # Wagtail 8 moved the search query model to the search_promotions app.
        # The fixture still uses the old name, so rename it while loading
        # (the fixture file itself stays as it is).
        with open(fixture_file, encoding='utf-8') as f:
            records = json.load(f)
        # Page permissions now point at auth.Permission instead of a string.
        permission_codenames = {
            'add': 'add_page', 'edit': 'change_page',
            'publish': 'publish_page', 'lock': 'lock_page',
        }
        # Pages now belong to a locale; use the default one created by migrations.
        default_locale_id = Locale.get_default().pk
        for record in records:
            if record['model'] == 'wagtailcore.page':
                record['fields'].setdefault('locale', default_locale_id)
            if record['model'] == 'wagtailcore.grouppagepermission':
                kind = record['fields'].pop('permission_type', None)
                if kind is not None:
                    record['fields']['permission'] = [
                        permission_codenames[kind], 'wagtailcore', 'page']
            if record['model'] in ('wagtailsearch.query', 'wagtailsearch.querydailyhits'):
                record['model'] = record['model'].replace(
                    'wagtailsearch.', 'wagtailsearchpromotions.')
        with tempfile.TemporaryDirectory() as tmp:
            patched = os.path.join(tmp, 'bakerydemo.json')
            with open(patched, 'w', encoding='utf-8') as f:
                json.dump(records, f)
            call_command('loaddata', patched, verbosity=0)
        call_command('update_index', verbosity=0)

        print("Awesome. Your data is loaded! The bakery's doors are almost ready to open...")
