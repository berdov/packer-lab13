"""Generate local NoCloud media. No private key goes into either ISO."""
import io, pathlib, subprocess, pycdlib
root = pathlib.Path('.local')
root.mkdir(mode=0o700,exist_ok=True)
for stage in ('build','run'):
    key = root / stage
    if not key.exists():
        subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f',str(key)],check=True)
    public = key.with_suffix('.pub').read_text().strip()
    iso = pycdlib.PyCdlib()
    iso.new(interchange_level=3,vol_ident='cidata',rock_ridge='1.09',joliet=3)
    for name, value in {
        'meta-data': f'instance-id: pr13-{stage}\nlocal-hostname: pr13-{stage}\n',
        'user-data': f'#cloud-config\nssh_pwauth: false\nssh_authorized_keys:\n  - {public}\n'
    }.items():
        data = value.encode()
        iso.add_fp(io.BytesIO(data),len(data),iso_path='/'+name.upper().replace('-','_')+';1',rr_name=name,joliet_path='/'+name)
    iso.write(str(key)+'.iso')
    iso.close()
