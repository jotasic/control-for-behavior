using UnityEngine;
using PatrolSimulator.Network;
using PatrolSimulator.Agent;
using PatrolSimulator.Effects;

namespace PatrolSimulator
{
    /// <summary>
    /// 씬 전체의 컴포넌트 초기화 순서를 관리하고 연결 상태를 로그로 표시하는 싱글톤 매니저.
    ///
    /// 초기화 순서:
    /// 1. ZmqServer (소켓 바인딩)
    /// 2. EnemySensor (감지 준비)
    /// 3. PatrolAgent (이동 준비)
    /// 4. AlarmEffect (효과 준비)
    ///
    /// 씬에 하나만 존재해야 하며, 중복 인스턴스는 자동으로 제거됩니다.
    /// </summary>
    public class GameManager : MonoBehaviour
    {
        // ──────────────────────────────────────────────────────────────────────
        // 싱글톤
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>GameManager 싱글톤 인스턴스</summary>
        public static GameManager Instance { get; private set; }

        // ──────────────────────────────────────────────────────────────────────
        // Inspector 설정 필드
        // ──────────────────────────────────────────────────────────────────────

        [Header("핵심 컴포넌트 참조")]
        [Tooltip("ZeroMQ 통신 서버 컴포넌트")]
        [SerializeField] private ZmqServer zmqServer;

        [Tooltip("순찰 에이전트 컴포넌트")]
        [SerializeField] private PatrolAgent patrolAgent;

        [Tooltip("적 감지 센서 컴포넌트")]
        [SerializeField] private EnemySensor enemySensor;

        [Tooltip("알람 효과 컴포넌트")]
        [SerializeField] private AlarmEffect alarmEffect;

        [Header("디버그 설정")]
        [Tooltip("상세 초기화 로그 출력 여부")]
        [SerializeField] private bool verboseLogging = true;

        // ──────────────────────────────────────────────────────────────────────
        // Unity 생명주기
        // ──────────────────────────────────────────────────────────────────────

        private void Awake()
        {
            // 싱글톤 패턴 적용: 중복 인스턴스 제거
            if (Instance != null && Instance != this)
            {
                Debug.LogWarning("[GameManager] 중복 인스턴스 감지. 현재 오브젝트를 제거합니다.");
                Destroy(gameObject);
                return;
            }

            Instance = this;

            // 씬 전환 시에도 GameManager 유지
            DontDestroyOnLoad(gameObject);
        }

        private void Start()
        {
            LogInfo("=== PatrolSimulator 초기화 시작 ===");
            InitializeComponents();
            LogConnectionStatus();
            LogInfo("=== PatrolSimulator 초기화 완료 ===");
        }

        private void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
        }

        // ──────────────────────────────────────────────────────────────────────
        // 초기화
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// 씬의 컴포넌트를 초기화 순서에 맞게 참조를 확인하고 연결합니다.
        /// Inspector에서 연결되지 않은 컴포넌트는 자동으로 탐색합니다.
        /// </summary>
        private void InitializeComponents()
        {
            // 1단계: ZmqServer 초기화 확인 (가장 먼저 실행되어야 함)
            if (zmqServer == null)
            {
                zmqServer = FindObjectOfType<ZmqServer>();
                LogInfo($"ZmqServer 자동 탐색: {(zmqServer != null ? "성공" : "실패")}");
            }
            else
            {
                LogInfo("ZmqServer: Inspector에서 연결됨.");
            }

            if (zmqServer == null)
            {
                Debug.LogError("[GameManager] ZmqServer를 찾을 수 없습니다! 씬에 ZmqServer 컴포넌트를 추가하세요.");
                return;
            }

            // ZmqServer 준비 대기 확인
            if (!zmqServer.IsReady)
            {
                Debug.LogWarning("[GameManager] ZmqServer가 아직 준비되지 않았습니다. 초기화 중...");
            }

            // 2단계: EnemySensor 확인
            if (enemySensor == null)
            {
                enemySensor = FindObjectOfType<EnemySensor>();
                LogInfo($"EnemySensor 자동 탐색: {(enemySensor != null ? "성공" : "실패")}");
            }
            else
            {
                LogInfo("EnemySensor: Inspector에서 연결됨.");
            }

            // 3단계: PatrolAgent 확인
            if (patrolAgent == null)
            {
                patrolAgent = FindObjectOfType<PatrolAgent>();
                LogInfo($"PatrolAgent 자동 탐색: {(patrolAgent != null ? "성공" : "실패")}");
            }
            else
            {
                LogInfo("PatrolAgent: Inspector에서 연결됨.");
            }

            // 4단계: AlarmEffect 확인
            if (alarmEffect == null)
            {
                alarmEffect = FindObjectOfType<AlarmEffect>();
                LogInfo($"AlarmEffect 자동 탐색: {(alarmEffect != null ? "성공" : "실패")}");
            }
            else
            {
                LogInfo("AlarmEffect: Inspector에서 연결됨.");
            }
        }

        /// <summary>
        /// 모든 컴포넌트의 연결 상태를 로그로 출력합니다.
        /// 누락된 컴포넌트는 경고로 표시합니다.
        /// </summary>
        private void LogConnectionStatus()
        {
            LogInfo("──────────────────────────────────────────");
            LogInfo("[연결 상태 보고서]");
            LogComponentStatus("ZmqServer",   zmqServer   != null);
            LogComponentStatus("PatrolAgent", patrolAgent != null);
            LogComponentStatus("EnemySensor", enemySensor != null);
            LogComponentStatus("AlarmEffect", alarmEffect != null);

            if (zmqServer != null)
            {
                LogInfo($"ZmqServer 준비 상태: {(zmqServer.IsReady ? "Ready" : "Not Ready")}");
                LogInfo("PUB 소켓 (상태 송신): tcp://*:5555");
                LogInfo("SUB 소켓 (명령 수신): tcp://*:5556");
                LogInfo("Python 클라이언트에서 아래 주소로 연결하세요:");
                LogInfo("  PUB → tcp://localhost:5555 (Python SUB)");
                LogInfo("  SUB → tcp://localhost:5556 (Python PUB)");
            }

            LogInfo("──────────────────────────────────────────");
        }

        // ──────────────────────────────────────────────────────────────────────
        // 공개 메서드
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// ZmqServer 컴포넌트를 반환합니다.
        /// </summary>
        public ZmqServer GetZmqServer() => zmqServer;

        /// <summary>
        /// PatrolAgent 컴포넌트를 반환합니다.
        /// </summary>
        public PatrolAgent GetPatrolAgent() => patrolAgent;

        /// <summary>
        /// EnemySensor 컴포넌트를 반환합니다.
        /// </summary>
        public EnemySensor GetEnemySensor() => enemySensor;

        /// <summary>
        /// AlarmEffect 컴포넌트를 반환합니다.
        /// </summary>
        public AlarmEffect GetAlarmEffect() => alarmEffect;

        // ──────────────────────────────────────────────────────────────────────
        // 유틸리티
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// 컴포넌트 연결 상태를 포맷에 맞게 로그로 출력합니다.
        /// </summary>
        /// <param name="componentName">컴포넌트 이름</param>
        /// <param name="isConnected">연결 여부</param>
        private void LogComponentStatus(string componentName, bool isConnected)
        {
            if (isConnected)
                LogInfo($"  [{componentName}] 연결됨 (OK)");
            else
                Debug.LogWarning($"[GameManager]   [{componentName}] 연결 안 됨 (MISSING)");
        }

        /// <summary>
        /// verboseLogging이 활성화된 경우에만 로그를 출력합니다.
        /// </summary>
        /// <param name="message">출력할 메시지</param>
        private void LogInfo(string message)
        {
            if (verboseLogging)
                Debug.Log($"[GameManager] {message}");
        }
    }
}
