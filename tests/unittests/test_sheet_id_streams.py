import unittest
from unittest import mock

from tap_google_sheets.client import GoogleClient
from tap_google_sheets.streams import SheetsLoadData, SpreadSheetMetadata


sheet_schema = {
    'type': 'object',
    'additionalProperties': False,
    'properties': {
        '__sdc_spreadsheet_id': {'type': ['null', 'string']},
        '__sdc_sheet_id': {'type': ['null', 'integer']},
        '__sdc_row': {'type': ['null', 'integer']},
        'value': {'type': ['null', 'string']},
    },
}
columns = [
    {
        'columnIndex': 1,
        'columnLetter': 'A',
        'columnName': 'value',
        'columnType': 'stringValue',
        'columnSkipped': False,
    }
]


def _sheet(sheet_id, title):
    return {
        'properties': {
            'sheetId': sheet_id,
            'title': title,
            'index': 0,
            'sheetType': 'GRID',
            'gridProperties': {
                'rowCount': 10,
                'columnCount': 1,
            },
        }
    }


class FakeClient:
    def get(self, **_kwargs):
        return {'sheets': [_sheet(0, 'First'), _sheet(123, 'Second')]}


class TestSheetIdStreams(unittest.TestCase):
    @mock.patch('tap_google_sheets.streams.schema.get_sheet_metadata', return_value=[sheet_schema, columns])
    def test_discovery_can_name_selected_sheet_stream_by_gid(self, _mocked_sheet_metadata):
        stream = SpreadSheetMetadata(FakeClient(), 'spreadsheet-id', sheet_id='123')

        schemas, field_metadata = stream.get_schemas()

        self.assertIn('gid:123', schemas)
        self.assertIn('gid:123', field_metadata)
        self.assertNotIn('Second', schemas)
        self.assertNotIn('gid:0', schemas)

    @mock.patch('tap_google_sheets.client.GoogleClient.get')
    @mock.patch('tap_google_sheets.streams.schema.get_sheet_metadata', return_value=[sheet_schema, columns])
    @mock.patch('tap_google_sheets.streams.get_selected_fields', return_value=[])
    @mock.patch('tap_google_sheets.streams.write_schema')
    @mock.patch('tap_google_sheets.streams.GoogleSheets.process_records')
    def test_load_data_uses_gid_stream_name_and_title_for_api(
        self,
        mock_process_records,
        mock_write_schema,
        _mocked_get_selected_fields,
        _mocked_sheet_metadata,
        mocked_get,
    ):
        client = GoogleClient('dummy_client_id', 'dummy_client_secret', 'dummy_refresh_token', 300)
        sheets_load_data = SheetsLoadData(
            client,
            'spreadsheet-id',
            '2019-01-01T00:00:00Z',
            batch_rows=200,
            sheet_id='1260142713',
        )

        sheets_load_data.load_data({}, {}, ['gid:1260142713'], [_sheet(1260142713, 'Sheet13')], 'time')

        mock_write_schema.assert_called_with({}, 'gid:1260142713')
        self.assertEqual(mock_process_records.call_args.kwargs['stream_name'], 'gid:1260142713')
        self.assertEqual(
            mock.call(
                api='sheets',
                endpoint='Sheet13',
                params='dateTimeRenderOption=SERIAL_NUMBER&valueRenderOption=FORMATTED_VALUE&majorDimension=ROWS',
                path="spreadsheets/spreadsheet-id/values/'Sheet13'!A2:A10",
            ),
            mocked_get.mock_calls[0],
        )


if __name__ == '__main__':
    unittest.main()
