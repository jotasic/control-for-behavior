using UnityEngine;

namespace PatrolSimulator.Agent
{
    /// <summary>
    /// 에이전트 주변의 적을 Physics.OverlapSphere로 감지하는 센서 컴포넌트.
    /// PatrolAgent와 동일한 GameObject에 부착하여 사용합니다.
    /// </summary>
    public class EnemySensor : MonoBehaviour
    {
        // ──────────────────────────────────────────────────────────────────────
        // Inspector 설정 필드
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// 적 감지 반경 (Unity 단위).
        /// Inspector에서 조정할 수 있습니다.
        /// </summary>
        [Header("감지 설정")]
        [Tooltip("적을 감지할 구형 범위의 반경 (Unity 단위)")]
        [SerializeField] private float detectionRange = 5.0f;

        /// <summary>
        /// 적으로 인식할 GameObject의 태그.
        /// Inspector에서 조정하거나 TagManager에서 "Enemy" 태그를 미리 생성해야 합니다.
        /// </summary>
        [Tooltip("적으로 인식할 GameObject의 태그")]
        [SerializeField] private string enemyTag = "Enemy";

        // ──────────────────────────────────────────────────────────────────────
        // 공개 프로퍼티
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>현재 설정된 감지 반경</summary>
        public float DetectionRange => detectionRange;

        /// <summary>적으로 인식하는 태그</summary>
        public string EnemyTag => enemyTag;

        // ──────────────────────────────────────────────────────────────────────
        // Unity 생명주기
        // ──────────────────────────────────────────────────────────────────────

        private void OnValidate()
        {
            // Inspector에서 잘못된 값 입력 방지
            if (detectionRange < 0f)
                detectionRange = 0f;
        }

        // ──────────────────────────────────────────────────────────────────────
        // 공개 메서드
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// 현재 에이전트 위치에서 detectionRange 반경 내에 적이 있는지 확인합니다.
        /// Physics.OverlapSphere를 사용하여 3D 공간에서 enemyTag를 가진 콜라이더를 탐색합니다.
        /// </summary>
        /// <returns>감지 범위 내에 적이 하나 이상 존재하면 true, 없으면 false</returns>
        public bool IsEnemyDetected()
        {
            // 현재 GameObject의 위치를 중심으로 구형 감지 영역 생성
            Collider[] hitColliders = Physics.OverlapSphere(
                transform.position,
                detectionRange
            );

            // 감지된 콜라이더 중 enemyTag를 가진 것이 있는지 확인
            foreach (Collider col in hitColliders)
            {
                if (col.CompareTag(enemyTag))
                {
                    return true;
                }
            }

            return false;
        }

        // ──────────────────────────────────────────────────────────────────────
        // 디버그 시각화
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// Scene 뷰에서 감지 범위를 시각적으로 표시합니다.
        /// 적이 감지된 경우 빨간색, 미감지 시 초록색으로 표시됩니다.
        /// </summary>
        private void OnDrawGizmosSelected()
        {
            bool detected = Application.isPlaying && IsEnemyDetected();
            Gizmos.color = detected ? Color.red : Color.green;
            Gizmos.DrawWireSphere(transform.position, detectionRange);
        }
    }
}
