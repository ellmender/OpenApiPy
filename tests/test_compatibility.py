import struct
import unittest
from unittest.mock import Mock, patch

from google.protobuf.message import EncodeError
from twisted.internet.testing import StringTransport

from ctrader_open_api import Auth, Client, EndPoints, Protobuf, TcpProtocol
from ctrader_open_api.messages.OpenApiCommonMessages_pb2 import ProtoMessage
from ctrader_open_api.messages.OpenApiMessages_pb2 import ProtoOAApplicationAuthReq
from ctrader_open_api.messages.OpenApiModelMessages_pb2 import BUY, MARKET


class CompatibilityTests(unittest.TestCase):
    def test_protobuf_lookup_and_envelope_round_trip(self):
        request = ProtoOAApplicationAuthReq(clientId="test-id", clientSecret="test-secret")
        for name in ("ProtoOAApplicationAuthReq", "ApplicationAuthReq", request.payloadType):
            with self.subTest(name=name):
                self.assertIsInstance(Protobuf.get(name), ProtoOAApplicationAuthReq)

        envelope = ProtoMessage(
            payloadType=request.payloadType, payload=request.SerializeToString()
        )
        parsed = ProtoMessage.FromString(envelope.SerializeToString())
        self.assertEqual(Protobuf.extract(parsed), request)

    def test_proto2_required_fields_and_enums(self):
        with self.assertRaises(EncodeError):
            ProtoOAApplicationAuthReq(clientId="test-id").SerializeToString()
        self.assertEqual((BUY, MARKET), (1, 1))

    def test_tcp_protocol_round_trip(self):
        protocol = TcpProtocol()
        protocol.transport = StringTransport()
        protocol.factory = Mock()
        request = ProtoOAApplicationAuthReq(clientId="test-id", clientSecret="test-secret")
        protocol.send(request, instant=True, clientMsgId="test-message")

        wire_data = protocol.transport.value()
        self.assertEqual(struct.unpack_from("!I", wire_data)[0], len(wire_data) - 4)
        protocol.dataReceived(wire_data)

        protocol.factory.received.assert_called_once()
        (received,) = protocol.factory.received.call_args.args
        self.assertEqual(received.clientMsgId, "test-message")
        self.assertEqual(Protobuf.extract(received), request)

    def test_construct_client_with_demo_tls_endpoint(self):
        client = Client(EndPoints.PROTOBUF_DEMO_HOST, EndPoints.PROTOBUF_PORT, TcpProtocol)
        self.assertFalse(client.isConnected)

    @patch("ctrader_open_api.auth.requests.get")
    def test_auth_redirect_and_token_methods(self, get):
        redirect_uri = "https://example.com/callback"
        auth = Auth("test-id", "test-secret", redirect_uri)
        self.assertEqual(
            auth.getAuthUri(),
            f"{EndPoints.AUTH_URI}?client_id=test-id&redirect_uri={redirect_uri}&scope=trading",
        )
        token = {"accessToken": "test-token"}
        get.return_value.json.return_value = token
        common_params = {
            "client_id": "test-id",
            "client_secret": "test-secret",
        }

        self.assertEqual(auth.getToken("test-code"), token)
        get.assert_called_once_with(
            EndPoints.TOKEN_URI,
            params={
                **common_params,
                "grant_type": "authorization_code",
                "code": "test-code",
                "redirect_uri": redirect_uri,
            },
        )

        get.reset_mock()
        self.assertEqual(auth.refreshToken("test-refresh"), token)
        get.assert_called_once_with(
            EndPoints.TOKEN_URI,
            params={
                **common_params,
                "grant_type": "refresh_token",
                "refresh_token": "test-refresh",
            },
        )
