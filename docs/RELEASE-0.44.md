# Do AI 0.44.0

- Grouped pull-down dashboard: timer, compact music, clipboard, notes and utility tiles. Mouse wheel and touchpad navigation remain available.
- Restored bottom navigation for WhatsApp, Telegram, Instagram, agents and mail. Phone, screen analysis and app exit are dashboard utilities.
- Music updates use a dedicated Qt notification instead of rebuilding the complete workspace state. Active external playback takes priority over a lingering local player.
- Subtle track transitions and tile feedback; reduced-motion setting respected. Lyrics remain disabled.
- Regression checks cover track changes, pause, elapsed position, seeking and music character motion.
