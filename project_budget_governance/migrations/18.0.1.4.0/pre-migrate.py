def migrate(cr, version):
    """Pre-migration hooks for the 18.0.1.4.0 release.

    No transitional cleanup is required yet: budget policy fields use ORM
    defaults and the company backfill is handled in the post-migration script.
    """
