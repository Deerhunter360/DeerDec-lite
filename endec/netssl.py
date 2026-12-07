"""TLS context for the program's own HTTPS downloads (IPAWS, NWS, ...).

Some PCs fail with 'SSL: CERTIFICATE_VERIFY_FAILED ... unable to get local issuer certificate' because Python's
built-in certificate list lacks an intermediate certificate the server does not send.  The Windows certificate
store can fetch those itself, so use it when the 'truststore' package is installed (pip install truststore),
otherwise 'certifi', otherwise Python's default.  An extra CA file can be named in the environment variable
DEERDEC_CA_FILE (or ca_file in config.json -> set it as DEERDEC_CA_FILE)."""
import os
import ssl

_ctx = None


def context():
    global _ctx
    if _ctx is not None:
        return _ctx
    ctx = None
    try:
        import truststore
        ctx = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except Exception:
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ctx = ssl.create_default_context()
    extra = os.environ.get("DEERDEC_CA_FILE", "").strip()
    if extra and os.path.exists(extra):
        try:
            ctx.load_verify_locations(extra)
        except Exception:
            pass
    _ctx = ctx
    return ctx
