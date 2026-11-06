from pathlib import Path
import hashlib
p=Path(__file__).resolve().parent
parts=[p / f'M4_package.part{i:02d}' for i in range(1,10)]
data=b''.join(x.read_bytes() for x in parts)
expected='18c5cc99393490377b9a8347b71f23b94114a0c0ea280d7629ecca638c9db31c'
assert hashlib.sha256(data).hexdigest()==expected, 'Missing or corrupted part; ZIP not written'
out=p/'M4_Development_20261105.zip'
out.write_bytes(data)
print('Verified SHA-256:',expected,'\nWritten:',out)
