"""Cancel a running Hermes gateway turn (run by drivers/hermes.py with the Hermes interpreter, HERMES_HOME = the bench profile).

Why: `hermes -z` is only a client of the gateway (hermes_cli/main.py _run_oneshot_from_args -> launch_gateway_chat);
killing it detaches and the turn keeps running in the gateway ("Detached; accepted work continues at the gateway.",
hermes_cli/gateway_chat.py launch_from_args). The only way to stop it is the gateway's own `session.interrupt` RPC,
the same call `/stop` sends (hermes_cli/gateway_chat_view.py GatewayChatView.command).

usage: hermes_cancel.py interrupt SESSION_ID [SESSION_ID ...]   prints one JSON line per session
"""
import asyncio, json, sys


async def interrupt(sids):
    from hermes_cli.gateway_client import connect_gateway
    out = []
    async with connect_gateway() as client:
        for sid in sids:
            try:
                snap = await client.rpc("session.resume", session_id=sid)
                gen = snap.get("execution_generation", 0)
                res = await client.rpc("session.interrupt", session_id=sid, execution_generation=gen)
                out.append({"session": sid, "generation": gen, "result": res})
            except Exception as e:  # report and go on with the next one
                out.append({"session": sid, "error": f"{type(e).__name__}: {e}"})
    return out


def main():
    if len(sys.argv) < 3 or sys.argv[1] != "interrupt":
        sys.exit(__doc__)
    for row in asyncio.run(interrupt(sys.argv[2:])):
        print(json.dumps(row, default=str), flush=True)


if __name__ == "__main__":
    main()
