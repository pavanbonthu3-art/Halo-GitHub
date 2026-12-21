import asyncio,threading
from queue import SimpleQueue
notices=SimpleQueue()
async def send(index):
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
    manager=await Manager.request_async()
    session=manager.get_current_session()
    if not session:return False
    if index==1:return await session.try_skip_previous_async()
    if index==2:return await session.try_toggle_play_pause_async()
    if index==3:return await session.try_skip_next_async()
    from datetime import datetime,timezone
    t=session.get_timeline_properties()
    pos=t.position.total_seconds()
    info=session.get_playback_info()
    if info.playback_status.name=='PLAYING':
        dt=t.last_updated_time
        age=(datetime.now(timezone.utc)-dt.replace(tzinfo=dt.tzinfo or timezone.utc)).total_seconds()
        if 0<age<86400:pos+=age*(info.playback_rate or 1)
    target=min(t.end_time.total_seconds(),max(0,pos+(-10 if index==0 else 10)))
    return await session.try_change_playback_position_async(int(target*10000000))
def control(index):
    def work():
        try:
            if asyncio.run(send(index)):return
        except Exception:pass
        notices.put('Player does not support this control')
    threading.Thread(target=work,daemon=True).start()
