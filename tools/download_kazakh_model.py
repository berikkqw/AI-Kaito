from pathlib import Path
import hashlib,urllib.request,zipfile
ROOT=Path(__file__).resolve().parents[1]
NAME='vosk-model-small-kz-0.42'
SHA256='b6d6bfe6195c866805bd18b1f56723e4d2ba4866e81df1481006d0c5704fda4f'

def checksum(path):
    with path.open('rb') as source:return hashlib.file_digest(source,'sha256').hexdigest()

def main():
    cache=ROOT/'models'/'.downloads';cache.mkdir(parents=True,exist_ok=True)
    archive=cache/(NAME+'.zip')
    if not archive.is_file() or checksum(archive)!=SHA256:
        partial=archive.with_suffix('.part')
        with urllib.request.urlopen('https://alphacephei.com/vosk/models/'+NAME+'.zip',timeout=45) as response,partial.open('wb') as target:
            while block:=response.read(1024*256):target.write(block)
        with partial.open('rb') as source:
            if hashlib.file_digest(source,'sha256').hexdigest()!=SHA256:raise ValueError('Model checksum mismatch')
        partial.replace(archive)
    destination=(ROOT/'models').resolve()
    with zipfile.ZipFile(archive) as package:
        for item in package.infolist():
            if not (destination/item.filename).resolve().is_relative_to(destination):raise ValueError('Invalid archive path')
        package.extractall(destination)
    print(destination/NAME)

if __name__=='__main__':main()
