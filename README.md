# feedBAck-bot

## Run with Cloudflare Tunnel

The bot uses Telegram long polling by default. To receive Telegram updates through
a Cloudflare Tunnel, switch it to webhook mode:

1. Install the Python dependencies and `cloudflared`.
2. Set `BOT_TOKEN` and `OWNER_ID` as usual, then configure:

   ```sh
   export BOT_MODE=webhook
   export WEBHOOK_URL=https://bot.example.com
   export WEBHOOK_SECRET="$(openssl rand -hex 32)"
   export WEBHOOK_PATH=telegram
   export WEBHOOK_PORT=8080
   ```

   `WEBHOOK_URL` is the HTTPS hostname routed to the machine running this bot.
   The complete Telegram webhook endpoint is `WEBHOOK_URL/WEBHOOK_PATH`.
3. For a temporary test tunnel, start:

   ```sh
   cloudflared tunnel --url http://127.0.0.1:8080
   ```

   Set `WEBHOOK_URL` to the HTTPS `trycloudflare.com` hostname printed by that
   command. Start the tunnel before the bot. For a stable hostname, configure
   a named Cloudflare Tunnel public hostname to route to
   `http://127.0.0.1:8080`.
4. Start the bot with `python bot.py`.

Keep the tunnel and bot running. Store `WEBHOOK_SECRET` privately; Telegram
uses it to authenticate webhook requests. To return to long polling, unset
`BOT_MODE` or set it to `polling`.