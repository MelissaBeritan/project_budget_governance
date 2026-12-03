def migrate(cr, version):
    """Backfill budget policy defaults for companies created before 18.0.1.4.0."""
    if not version:
        return

    cr.execute(
        """
        UPDATE res_company
           SET budget_alert_threshold = COALESCE(budget_alert_threshold, 80.0),
               budget_block_threshold = COALESCE(budget_block_threshold, 100.0),
               budget_block_overrun = COALESCE(budget_block_overrun, TRUE)
        """
    )
