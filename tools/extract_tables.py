from pathlib import Path
from dataclasses import dataclass
from struct import unpack_from,pack,pack_into
import json

ROOT=Path(__file__).resolve().parent
GAME=ROOT/'original/EvilsDoom'

@dataclass(frozen=True)
class TextTable:
    indices: tuple[int, ...]
    records: dict[int, bytes]
    source: bytes

    @classmethod
    def read(cls, data: bytes):
        table_size = unpack_from('>H', data)[0]
        if table_size % 2 or not 2 <= table_size < len(data):
            raise ValueError('Invalid table size')
        indices = unpack_from(f'>{table_size // 2}H',data)
        distinct = sorted({offset for offset in indices if offset and offset != len(data)})
        if any(not table_size <= offset < len(data) for offset in distinct):
            raise ValueError('Offset outside text area')
        records = {offset:data[offset:data.index(0, offset)] for offset in distinct}
        return cls(indices, records, data)

    def repack_original(self):
        header = pack(f'>{len(self.indices)}H',*self.indices)
        result = bytearray(header)
        pos = len(header)
        for offset,text in self.records.items():
            if offset < pos:
                raise ValueError(f'Overlapping strings at {offset:04x}')
            result.extend(self.source[pos:offset])
            result.extend(text)
            result.append(0)
            pos = offset + len(text) + 1
        result.extend(self.source[pos:])
        return bytes(result)

    def extract(self):
        groups = {offset: [] for offset in self.records}
        for i,offset in enumerate(self.indices):
            if offset in groups:
                groups[offset].append(i)
        output=[]
        for offset, text in self.records.items():
            preview = ''.join(chr(b) if 32 <= b <= 126 else f'{{{b:02X}}}' for b in text)
            output.append({'offset':f'{offset:04x}', 'slots':groups[offset], 'source':preview})
        return output

    def repack(self, records):
        output = bytearray(len(self.indices)*2)
        remapped = {0: 0}
        original_end = len(output)
        for offset, source in self.records.items():
            output.extend(self.source[original_end:offset])
            remapped[offset] = len(output)
            output.extend(records.get(offset, source) + b'\0')
            original_end = offset+len(source)+1
        output.extend(self.source[original_end:])
        remapped[len(self.source)] = len(output)
        for index, old in enumerate(self.indices):
            pack_into('>H', output, 2*index, remapped[old])
        return output


if __name__ == '__main__':
    files = sorted((GAME/'CT').glob('CT*')) + [GAME/'OMD/IEXE.DAT']
    inventory = {}
    for source in files:
        data = source.read_bytes()
        table = TextTable.read(data)
        assert table.repack_original() == data, source
        inventory[source.relative_to(GAME).as_posix()] = table.extract()
    (ROOT/'dialogue-items.en.json').write_text(json.dumps(inventory, ensure_ascii=False, indent=2),encoding='utf-8')
    print(f'{len(inventory)} files; {sum(map(len,inventory.values()))} source records; original round trip exact')
