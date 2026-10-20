import asyncio
import sqlite3
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from kairo_worker.pipeline import run_scan_pipeline

# Reset scan state
conn = sqlite3.connect("D:/KAIRO/kairo_dev.db")
conn.execute("UPDATE scans SET status = 'pending' WHERE id = 'scn_66702df0463347446f5bcf9a'")
conn.execute("DELETE FROM findings WHERE scan_id = 'scn_66702df0463347446f5bcf9a'")
conn.execute("DELETE FROM route_inventories WHERE scan_id = 'scn_66702df0463347446f5bcf9a'")
conn.commit()
conn.close()

async def rescan():
    engine = create_async_engine("sqlite+aiosqlite:///D:/KAIRO/kairo_dev.db")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        scan = await run_scan_pipeline("scn_66702df0463347446f5bcf9a", session)
        print("Pipeline executed, scan status:", scan.status)

asyncio.run(rescan())
