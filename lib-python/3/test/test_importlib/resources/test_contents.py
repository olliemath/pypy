import unittest
from importlib import resources

from . import data01
from . import util


class ContentsTests:
    expected = {
        '__init__.py',
        'binary.file',
        'subdirectory',
        'utf-16.file',
        'utf-8.file',
    }

    def test_contents(self):
        contents = {path.name for path in resources.files(self.data).iterdir()}
        assert self.expected <= contents


class ContentsDiskTests(ContentsTests, unittest.TestCase):
    def setUp(self):
        self.data = data01


class ContentsZipTests(ContentsTests, util.ZipSetup, unittest.TestCase):
    pass


class FunctionalContentsTests(unittest.TestCase):
    def test_contents_multiple_path_names_is_deprecated(self):
        with self.assertWarns(DeprecationWarning):
            names = set(resources.contents(data01, 'subdirectory'))
        self.assertEqual(names, {'__init__.py', 'binary.file'})

    def test_resource_alias_removed(self):
        self.assertNotIn('Resource', resources.__all__)
        self.assertFalse(hasattr(resources, 'Resource'))


class ContentsNamespaceTests(ContentsTests, unittest.TestCase):
    expected = {
        # no __init__ because of namespace design
        # no subdirectory as incidental difference in fixture
        'binary.file',
        'utf-16.file',
        'utf-8.file',
    }

    def setUp(self):
        from . import namespacedata01

        self.data = namespacedata01
