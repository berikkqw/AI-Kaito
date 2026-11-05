# 0.39

- Wheel down on Home opens the tools dashboard; wheel up returns Home. Pixel deltas support touchpads. Chat and other scrolling pages keep their own scrolling. Gestures are debounced and blocked during dialogs/approvals.
- Media polls every second. Windows timeline timestamps advance the playhead, pause stops it, and unknown duration displays a dash instead of 0:00 / 0:00. Long track titles scroll. External players must publish a Windows media session. Spotify synchronized lyrics are not integrated.
- Music listening adds a gentle smile/head sway, subordinate to speech/listening states and reduced-motion settings. This is an ambient animation, not beat detection.
- Eye animation uses continuous texture deformation instead of circular cheek replacement patches.
- Binance adds read-only USDⓈ-M Futures balances and positions: wallet, available balance, unrealized PnL, entry/mark/liquidation prices. No trading endpoints, COIN-M, Earn or Funding. Credentials stay in Windows credential storage and outside AI context.
- Full suite: 761 passed; additional media timestamp/paused-session regression passed separately (762 distinct tests). Three-language rendering and wheel/chat scroll behavior passed. Packaged source/resource parity passed. Real account balances were not accessed.
