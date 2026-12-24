from decisionio import *
def intake():
 p=D.parent/'foreman/intake/army-bazooka-01/applied.json'
 incoming=jload(p);target=D/'army-bazooka-tooltip'/'receipt.json'
 assert incoming['paths']==jload(target)['files'] and incoming['unchanged_count']==58
 assert all(lp.hashfile(D.parent/q)==h for q,h in incoming['proof'].items())
 assert jload(D.parent/'foreman/bazooka-01-role.json')['actor']=='army_bazooka'
 original=jload(D/'decisions/army_bazooka-003.json')
 assert original['scope_verification']=='native_verified'
 revision=[f'../{x}'for x in ('foreman/intake/army-bazooka-01/applied.json','foreman/bazooka-01-role.json')]
 evidence=many([original['proof'],*revision])
 original.update(integration='tooltip_integrated_only',integration_time=incoming['integrated_at'],proof=evidence,evidence_hash=rawsha(jsonb({s:lp.hashfile(D/s.split('#')[0])for s in evidence.split('|')})),player_text='Anti-tank/Anti-aircraft infantry. Strong vs Tanks, Aircraft Weak vs Infantry',player_text_source='mods/cameo/ContentPacks/TiberianDawn/Shared/translations/en.ftl:13',role_note='Tooltip corrected in isolated integration. Combat kit retained.',revision_approved='description_only',peer_price_pending=True)
 write_event('army_bazooka',4,original,3)
if __name__=='__main__':intake()
