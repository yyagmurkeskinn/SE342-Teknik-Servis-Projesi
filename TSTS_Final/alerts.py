"""FR-09 ve FR-10. Görülebilir kayıtlar üzerinden güncel kurallı uyarı."""
THRESHOLD = 2500
PENDING_QUOTE = 'Müşteri Kararı Bekleniyor'
PENDING_REQUEST = 'Teklif Onayı Bekleniyor'

def eligible_alerts(visible_rows):
    # Uyarı için hem teklif hem süreç beklemede olmalı ve sınır dahildir.
    return [row for row in visible_rows
            if row['teklif_durumu'] == PENDING_QUOTE
            and row['durum'] == PENDING_REQUEST
            and row['tutar'] is not None
            and row['tutar'] >= THRESHOLD]
