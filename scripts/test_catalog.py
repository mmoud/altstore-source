"""Permission extraction must not silently drop declared or encrypted code."""
import plistlib
import struct
import unittest

from catalog import macho_entitlements

def executable(command=b'', payload=b''):
    header = struct.pack('<8I',0xFEEDFACF,0x0100000C,0,2,1 if command else 0,len(command),0,0)
    return header + command + payload

class PermissionsTest(unittest.TestCase):
    def test_unsigned_app_has_no_entitlements(self):
        self.assertEqual(macho_entitlements(executable()),set())

    def test_xml_permissions_exclude_only_required_identity_keys(self):
        entitlements = plistlib.dumps({'application-identifier':'TEAM.app','com.apple.developer.team-identifier':'TEAM','com.apple.developer.associated-domains':['applinks:example.org'],'get-task-allow':True})
        blob = struct.pack('>II',0xFADE7171,8+len(entitlements)) + entitlements
        signature = struct.pack('>5I',0xFADE0CC0,20+len(blob),1,5,20) + blob
        binary = executable(struct.pack('<4I',0x1D,16,48,len(signature)),signature)
        self.assertEqual(macho_entitlements(binary),{'com.apple.developer.associated-domains','get-task-allow'})

    def test_encrypted_app_is_rejected(self):
        binary = executable(struct.pack('<6I',0x2C,24,0,0,1,0))
        with self.assertRaisesRegex(ValueError,'Encrypted'):
            macho_entitlements(binary)

    def test_der_only_permissions_are_not_assumed_empty(self):
        blob = struct.pack('>II',0xFADE7172,8)
        signature = struct.pack('>5I',0xFADE0CC0,28,1,7,20) + blob
        binary = executable(struct.pack('<4I',0x1D,16,48,len(signature)),signature)
        with self.assertRaisesRegex(ValueError,'DER-only'):
            macho_entitlements(binary)

if __name__ == '__main__':
    unittest.main()
