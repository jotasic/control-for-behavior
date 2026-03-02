using System;
using System.Threading;
using NetMQ;
using NetMQ.Sockets;
using UnityEngine;

namespace PatrolSimulator.Network
{
    /// <summary>
    /// ZeroMQ(NetMQ)를 사용하여 Python BT와 통신하는 서버 컴포넌트.
    ///
    /// 아키텍처:
    /// - PublisherSocket (tcp://*:5555): 에이전트 상태를 Python에 송신 (PUB)
    /// - SubscriberSocket (tcp://*:5556): Python 명령을 수신 (SUB)
    ///
    /// Unity가 서버(bind) 역할을 하며, Python이 클라이언트(connect) 역할을 합니다.
    /// 명령 수신은 Unity 메인 스레드의 부하를 줄이기 위해 백그라운드 스레드에서 처리됩니다.
    /// </summary>
    public class ZmqServer : MonoBehaviour
    {
        // ──────────────────────────────────────────────────────────────────────
        // 설정 상수
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>상태 송신 PUB 소켓 포트</summary>
        private const string PublisherAddress = "tcp://*:5555";

        /// <summary>명령 수신 SUB 소켓 포트</summary>
        private const string SubscriberAddress = "tcp://*:5556";

        /// <summary>수신 스레드 종료 대기 타임아웃 (밀리초)</summary>
        private const int ThreadJoinTimeoutMs = 1000;

        // ──────────────────────────────────────────────────────────────────────
        // 소켓 및 스레드 관련 필드
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>상태 송신용 PUB 소켓</summary>
        private PublisherSocket _publisher;

        /// <summary>명령 수신용 SUB 소켓</summary>
        private SubscriberSocket _subscriber;

        /// <summary>명령 수신 백그라운드 스레드</summary>
        private Thread _receiveThread;

        /// <summary>백그라운드 스레드 실행 제어 플래그</summary>
        private volatile bool _isRunning;

        // ──────────────────────────────────────────────────────────────────────
        // 공개 인터페이스
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// 가장 최근에 수신한 명령 JSON 문자열.
        /// 백그라운드 스레드에서 갱신되므로 volatile로 선언합니다.
        /// null이면 아직 명령이 수신되지 않았음을 의미합니다.
        /// </summary>
        public volatile string LatestCommand;

        /// <summary>소켓 초기화 완료 여부</summary>
        public bool IsReady { get; private set; }

        // ──────────────────────────────────────────────────────────────────────
        // Unity 생명주기
        // ──────────────────────────────────────────────────────────────────────

        private void Awake()
        {
            InitializeSockets();
        }

        private void OnDestroy()
        {
            Shutdown();
        }

        // ──────────────────────────────────────────────────────────────────────
        // 초기화 및 종료
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// ZeroMQ 소켓을 초기화하고 백그라운드 수신 스레드를 시작합니다.
        /// Unity에서 NetMQ를 사용하기 위해 AsyncIO.ForceDotNet.Force() 호출이 필수입니다.
        /// </summary>
        private void InitializeSockets()
        {
            try
            {
                // Unity 환경에서 NetMQ가 올바른 .NET 비동기 IO를 사용하도록 강제 설정
                // 이 호출이 없으면 Unity에서 NetMQ가 정상 동작하지 않습니다.
                AsyncIO.ForceDotNet.Force();

                // PUB 소켓 초기화 및 바인딩
                _publisher = new PublisherSocket();
                _publisher.Bind(PublisherAddress);
                Debug.Log($"[ZmqServer] PUB 소켓 바인딩 완료: {PublisherAddress}");

                // SUB 소켓 초기화, 바인딩 및 전체 토픽 구독
                _subscriber = new SubscriberSocket();
                _subscriber.Bind(SubscriberAddress);
                _subscriber.SubscribeToAnyTopic(); // 모든 메시지 수신
                Debug.Log($"[ZmqServer] SUB 소켓 바인딩 완료: {SubscriberAddress}");

                // 백그라운드 수신 스레드 시작
                _isRunning = true;
                _receiveThread = new Thread(ReceiveLoop)
                {
                    IsBackground = true,    // Unity 종료 시 자동 종료
                    Name = "ZmqReceiveThread"
                };
                _receiveThread.Start();

                IsReady = true;
                Debug.Log("[ZmqServer] ZeroMQ 서버 초기화 완료. Python 클라이언트 연결 대기 중...");
            }
            catch (Exception ex)
            {
                Debug.LogError($"[ZmqServer] 초기화 실패: {ex.Message}");
                IsReady = false;
            }
        }

        /// <summary>
        /// 모든 소켓과 스레드를 안전하게 종료합니다.
        /// NetMQConfig.Cleanup()은 반드시 호출해야 메모리 누수를 방지할 수 있습니다.
        /// </summary>
        private void Shutdown()
        {
            Debug.Log("[ZmqServer] ZeroMQ 서버 종료 시작...");

            // 수신 스레드 종료 신호 전송
            _isRunning = false;

            // 스레드 종료 대기
            if (_receiveThread != null && _receiveThread.IsAlive)
            {
                _receiveThread.Join(ThreadJoinTimeoutMs);
            }

            // PUB 소켓 해제
            try
            {
                _publisher?.Close();
                _publisher?.Dispose();
            }
            catch (Exception ex)
            {
                Debug.LogWarning($"[ZmqServer] PUB 소켓 해제 중 오류: {ex.Message}");
            }

            // SUB 소켓 해제
            try
            {
                _subscriber?.Close();
                _subscriber?.Dispose();
            }
            catch (Exception ex)
            {
                Debug.LogWarning($"[ZmqServer] SUB 소켓 해제 중 오류: {ex.Message}");
            }

            // NetMQ 전역 컨텍스트 정리 (반드시 마지막에 호출)
            NetMQConfig.Cleanup();
            Debug.Log("[ZmqServer] ZeroMQ 서버 종료 완료.");
        }

        // ──────────────────────────────────────────────────────────────────────
        // 공개 메서드
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// 에이전트 상태 JSON을 PUB 소켓을 통해 Python으로 송신합니다.
        /// Unity 메인 스레드에서 호출해야 합니다.
        /// </summary>
        /// <param name="json">송신할 JSON 문자열</param>
        public void PublishState(string json)
        {
            if (!IsReady || _publisher == null)
                return;

            try
            {
                // 비블로킹 모드로 메시지 전송
                _publisher.TrySendFrame(json);
            }
            catch (Exception ex)
            {
                Debug.LogWarning($"[ZmqServer] 상태 송신 실패: {ex.Message}");
            }
        }

        // ──────────────────────────────────────────────────────────────────────
        // 백그라운드 수신 루프
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// 백그라운드 스레드에서 실행되는 명령 수신 루프.
        /// Python이 전송한 명령을 지속적으로 대기하고 LatestCommand에 저장합니다.
        /// </summary>
        private void ReceiveLoop()
        {
            Debug.Log("[ZmqServer] 수신 스레드 시작.");

            while (_isRunning)
            {
                try
                {
                    // 100ms 타임아웃으로 비블로킹 수신
                    // 타임아웃 동안 메시지가 없으면 false 반환 → 루프 지속
                    if (_subscriber.TryReceiveFrameString(
                            TimeSpan.FromMilliseconds(100),
                            out string message))
                    {
                        if (!string.IsNullOrEmpty(message))
                        {
                            // 최신 명령 갱신 (volatile 쓰기는 원자적)
                            LatestCommand = message;
                        }
                    }
                }
                catch (Exception ex)
                {
                    // 종료 중 발생하는 예외는 무시
                    if (_isRunning)
                    {
                        Debug.LogWarning($"[ZmqServer] 수신 중 오류: {ex.Message}");
                    }
                }
            }

            Debug.Log("[ZmqServer] 수신 스레드 종료.");
        }
    }
}
