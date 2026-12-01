import unittest,zlib,io,tarfile,random
from src.random_archive import decode_window,tar_headers
class ArchiveAccess(unittest.TestCase):
 def test_independent_decode_is_byte_exact(self):
  # Incompressible contents exercise stored blocks while headers are compressed.
  random_bytes=random.Random(17).randbytes(600000)
  stream=io.BytesIO()
  with tarfile.open(fileobj=stream,mode='w') as tar:
   for i in range(4):
    entry=tarfile.TarInfo(f'train_val_images/Aves/Species name/{i}.jpg');entry.size=len(random_bytes);tar.addfile(entry,io.BytesIO(random_bytes))
  plain=stream.getvalue();packed=zlib.compress(plain,6,wbits=31);decoded,skip=decode_window(packed[100000:])
  pos=plain.find(decoded[:65536]);self.assertGreaterEqual(pos,0);self.assertEqual(plain[pos:pos+len(decoded)],decoded);self.assertGreater(len(tar_headers(decoded)),0)
 def test_non_tar_text_does_not_become_a_header(self):
  self.assertEqual(tar_headers(b'train_val_images/Aves/not-a-header.jpg'+b'\0'*1024),[])
if __name__=='__main__':unittest.main()
