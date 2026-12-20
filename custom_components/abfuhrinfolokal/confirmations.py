"""One explicit confirmation contract for every explicit approval."""
CONFIRMATIONS = {'source_delete_confirm': ('Löschen', 'Delete', True), 'backup_delete_confirm': ('Löschen', 'Delete', True), 'cards_reset': ('Zurücksetzen', 'Reset', True), 'favorite_delete_confirm': ('Löschen', 'Delete', True), 'image_delete_confirm': ('Löschen', 'Delete', True), 'assignment_delete': ('Löschen', 'Delete', True), 'rule_confirm': ('Löschen', 'Delete', True), 'manual_delete': ('Löschen', 'Delete', True), 'reminder_delete_confirm': ('Löschen', 'Delete', True), 'calendar_delete': ('Löschen', 'Delete', True), 'history_delete': ('Löschen', 'Delete', True), 'mapping_reset': ('Zurücksetzen', 'Reset', True), 'types_reset_confirm': ('Zurücksetzen', 'Reset', True), 'full_reset': ('Zurücksetzen', 'Reset', True), 'analysis_revoke': ('Widerrufen', 'Revoke', True), 'backup_restore': ('Wiederherstellen', 'Restore', True), 'backup_create': ('Erstellen', 'Create', False), 'preview': ('Importieren', 'Import', False), 'missed_close_confirm': ('Bestätigen', 'Confirm', False)}

def confirmation_word(step, lang):
    return CONFIRMATIONS[step][1 if lang == 'en' else 0]

def confirmed(step, lang, values):
    """Only a literal boolean True is approval, except for complete reset."""
    if not isinstance(values, dict):
        return False
    value = values.get('confirm')
    if step != 'full_reset':
        return value is True
    return isinstance(value, str) and value in CONFIRMATIONS[step][:2]


def presentation(step, lang):
    return {'confirmation_word': confirmation_word(step, lang) if step == 'full_reset' else '',
            'confirmation_destructive': '1' if CONFIRMATIONS[step][2] else '0'}
