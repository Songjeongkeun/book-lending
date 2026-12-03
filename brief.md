```json
{
  "overview": {
    "project_name": "사내 도서 대여 서비스",
    "team_name": "오르빗팀",
    "team_members": [
      "김하나",
      "이두리"
    ],
    "written_on": "2026-12-04",
    "summary": "직원이 사내 책장의 책을 검색해 바로 빌리고 반납하게 해서, 누가 어떤 책을 가지고 있는지 항상 알 수 있게 한다."
  },
  "user_problem": {
    "target_users": "사내 책장의 책을 빌려 읽는 직원",
    "usage_context": "읽고 싶은 책이 책장에 있는지, 누가 빌려 갔는지 확인할 때",
    "current_method": "책장 옆 종이 장부에 이름과 책 제목을 손으로 적는다.",
    "pain_points": "장부에 적지 않고 가져가는 일이 많아, 책이 어디 있는지 알 수 없다.",
    "evidence": [
      "지난 분기 책 120권 중 행방을 모르는 책 9권"
    ]
  },
  "goals": {
    "expected_change": "직원이 자리에서 책이 있는지 확인하고, 빌린 사람과 반납 예정일이 기록으로 남는다.",
    "metrics": [
      {
        "name": "행방을 모르는 책 수",
        "current_value": "9권",
        "target_value": "0권",
        "measurement_method": "분기 말에 책장의 실제 책과 저장된 대여 기록을 비교한다.",
        "measurement_timing": "출시 3개월 뒤"
      }
    ]
  },
  "release_scope": {
    "features": [
      {
        "id": "FEAT-001",
        "name": "도서 목록 보기",
        "behavior_and_value": "등록된 책의 제목, 저자, 대여 상태를 보여 주고, 제목으로 검색한다.",
        "priority": "높음",
        "included_in_release": true,
        "done_criteria": [
          "목록에 등록된 모든 책이 제목, 저자, 대여 상태와 함께 나타난다.",
          "검색어를 입력하면 제목에 그 글자가 들어 있는 책만 나타난다.",
          "검색 결과가 없으면 \"찾는 책이 없습니다\"라고 나타난다.",
          "검색은 영문 대소문자를 구분하지 않는다."
        ]
      },
      {
        "id": "FEAT-002",
        "name": "도서 등록",
        "behavior_and_value": "제목과 저자를 입력하면 책을 목록에 추가한다.",
        "priority": "중간",
        "included_in_release": true,
        "done_criteria": [
          "제목과 저자를 입력해 등록하면 목록에 '대여 가능' 상태로 나타난다.",
          "제목이 비어 있으면 등록되지 않는다.",
          "제목 없이 책을 등록하려 하면 \"제목을 입력해 주세요\"라고 보여 준다.",
          "제목 없이 책을 등록하려 하면 입력한 저자를 유지하고 제목을 입력하게 한다.",
          "책 제목은 100자 이하 글자여야 한다.",
          "저자는 50자 이하 글자여야 한다.",
          "저자는 필수가 아니다.",
          "제목은 앞뒤 공백을 뺀 뒤 한 글자 이상이어야 한다."
        ]
      },
      {
        "id": "FEAT-003",
        "name": "도서 대여",
        "behavior_and_value": "대여 가능한 책에 빌리는 사람 이름을 입력하면 대여 기록을 저장한다.",
        "priority": "높음",
        "included_in_release": true,
        "done_criteria": [
          "대여 가능한 책을 빌리면 상태가 '대여 중'으로 바뀌고 빌린 사람 이름과 반납 예정일이 나타난다.",
          "반납 예정일은 빌린 날에서 14일 뒤다.",
          "이미 대여 중인 책은 빌릴 수 없다.",
          "이미 대여 중인 책을 빌리려 하면 대여 기록을 저장하지 않는다.",
          "이미 대여 중인 책을 빌리려 하면 \"이미 대여 중인 책입니다\"라고 보여 준다.",
          "이미 대여 중인 책을 빌리려 하면 목록을 새로 불러와 지금 상태를 보여 준다.",
          "빌리는 사람 이름을 입력하지 않으면 대여 기록을 저장하지 않는다.",
          "빌리는 사람 이름을 입력하지 않으면 \"이름을 입력해 주세요\"라고 보여 준다.",
          "빌리는 사람 이름을 입력하지 않으면 이름을 입력하고 다시 대여 버튼을 누르게 한다.",
          "빌린 사람 이름은 20자 이하 글자여야 한다.",
          "빌린 사람 이름은 필수다.",
          "빌린 사람 이름은 앞뒤 공백을 뺀 뒤 한 글자 이상이어야 한다.",
          "저장에 실패하면 상태를 바꾸지 않고 다시 시도하게 한다."
        ]
      },
      {
        "id": "FEAT-004",
        "name": "도서 반납",
        "behavior_and_value": "대여 중인 책을 반납 처리하면 다시 빌릴 수 있게 된다.",
        "priority": "높음",
        "included_in_release": true,
        "done_criteria": [
          "대여 중인 책을 반납하면 상태가 '대여 가능'으로 바뀐다.",
          "반납한 책은 다른 사람이 다시 빌릴 수 있다.",
          "대여 가능한 책은 반납 처리할 수 없다.",
          "저장에 실패하면 상태를 바꾸지 않고 다시 시도하게 한다."
        ]
      }
    ],
    "out_of_scope": [
      "로그인",
      "예약 대기",
      "연체 알림",
      "책 삭제와 수정"
    ],
    "supported_platforms": [
      "PC 웹 브라우저"
    ],
    "project_type": "웹 서비스",
    "tech_stack": [
      {
        "area": "백엔드",
        "choice": "Python, FastAPI",
        "reason": "팀이 익숙하고 빠르게 만들 수 있다.",
        "origin": "explicit"
      },
      {
        "area": "화면",
        "choice": "React",
        "reason": "대여 상태를 새로고침 없이 바꿔 보여 줄 수 있다.",
        "origin": "explicit"
      },
      {
        "area": "데이터베이스",
        "choice": "SQLite",
        "reason": "별도 서버 없이 쓸 수 있다.",
        "origin": "explicit"
      }
    ],
    "service_components_and_integrations": "웹 화면, API 서버, 데이터베이스로 구성하고 외부 연동은 없다.",
    "access_install_and_run": "설치 없이 사내망에서 웹 주소로 접속한다."
  },
  "user_experience": {
    "flow": "도서 목록에서 책을 검색하고, 대여 가능한 책이면 이름을 입력해 빌린다.\n다 읽으면 도서 목록에서 반납한다.\n새 책은 도서 등록에서 추가한 뒤 도서 목록으로 돌아온다.",
    "screens": [
      {
        "id": null,
        "screen_or_step": "도서 목록",
        "displayed_information": "책 제목, 저자, 대여 상태, 빌린 사람 이름, 반납 예정일",
        "input_fields": [
          "검색어",
          "빌리는 사람 이름"
        ],
        "user_action": "검색하기, 대여 버튼 누르기, 반납 버튼 누르기, 책 등록 버튼 누르기",
        "next_screen": "도서 등록",
        "related_features": [
          "FEAT-001",
          "FEAT-003",
          "FEAT-004"
        ]
      },
      {
        "id": null,
        "screen_or_step": "도서 등록",
        "displayed_information": "입력 오류 안내",
        "input_fields": [
          "제목",
          "저자"
        ],
        "user_action": "내용을 입력하고 등록 버튼 누르기",
        "next_screen": "도서 목록",
        "related_features": [
          "FEAT-002"
        ]
      }
    ],
    "design_links": []
  },
  "policies": {
    "eligibility_and_permissions": "사내망에 접속한 직원은 누구나 책을 등록하고, 빌리고, 반납할 수 있다.",
    "behavior_and_state_changes": "책은 등록하면 '대여 가능', 빌리면 '대여 중', 반납하면 다시 '대여 가능' 상태가 된다.\n책 한 권은 한 번에 한 사람만 빌릴 수 있다.",
    "exceptions": [
      {
        "condition": "이미 대여 중인 책을 빌리려고 함",
        "system_response": "대여 기록을 저장하지 않는다.",
        "user_guidance": "\"이미 대여 중인 책입니다\"라고 보여 준다.",
        "recovery": "목록을 새로 불러와 지금 상태를 보여 준다.",
        "related_features": [
          "FEAT-003"
        ]
      },
      {
        "condition": "빌리는 사람 이름을 입력하지 않음",
        "system_response": "대여 기록을 저장하지 않는다.",
        "user_guidance": "\"이름을 입력해 주세요\"라고 보여 준다.",
        "recovery": "이름을 입력하고 다시 대여 버튼을 누르게 한다.",
        "related_features": [
          "FEAT-003"
        ]
      },
      {
        "condition": "제목 없이 책을 등록하려고 함",
        "system_response": "책을 등록하지 않는다.",
        "user_guidance": "\"제목을 입력해 주세요\"라고 보여 준다.",
        "recovery": "입력한 저자를 유지하고 제목을 입력하게 한다.",
        "related_features": [
          "FEAT-002"
        ]
      }
    ],
    "open_considerations": [
      "연체 알림과 예약 대기는 출시 후에 검토한다."
    ]
  },
  "data_rules": {
    "fields": [
      {
        "name": "책 제목",
        "purpose": "목록 표시와 검색",
        "source": "사용자 입력",
        "format_and_structure": "100자 이하 글자",
        "required": true,
        "related_features": [
          "FEAT-001",
          "FEAT-002"
        ]
      },
      {
        "name": "저자",
        "purpose": "목록 표시",
        "source": "사용자 입력",
        "format_and_structure": "50자 이하 글자",
        "required": false,
        "related_features": [
          "FEAT-001",
          "FEAT-002"
        ]
      },
      {
        "name": "대여 상태",
        "purpose": "빌릴 수 있는지 구분",
        "source": "시스템이 대여와 반납에 따라 바꿈",
        "format_and_structure": "대여 가능, 대여 중 가운데 하나",
        "required": true,
        "related_features": [
          "FEAT-001",
          "FEAT-003",
          "FEAT-004"
        ]
      },
      {
        "name": "빌린 사람 이름",
        "purpose": "누가 책을 가지고 있는지 표시",
        "source": "사용자 입력",
        "format_and_structure": "20자 이하 글자",
        "required": true,
        "related_features": [
          "FEAT-001",
          "FEAT-003"
        ]
      },
      {
        "name": "대여일과 반납 예정일",
        "purpose": "언제 빌렸고 언제까지 반납하는지 표시",
        "source": "시스템이 대여할 때 기록",
        "format_and_structure": "날짜 (반납 예정일은 대여일에서 14일 뒤)",
        "required": true,
        "related_features": [
          "FEAT-001",
          "FEAT-003"
        ]
      }
    ],
    "storage_and_management": "책과 대여 기록은 데이터베이스에 저장한다.\n반납한 대여 기록도 지우지 않고 반납일과 함께 남긴다.",
    "input_validation": "제목과 빌린 사람 이름은 앞뒤 공백을 뺀 뒤 한 글자 이상이어야 한다.\n검색은 영문 대소문자를 구분하지 않는다.",
    "error_and_integrity_handling": "한 책에 반납하지 않은 대여 기록은 하나만 있을 수 있다.\n저장에 실패하면 상태를 바꾸지 않고 다시 시도하게 한다."
  },
  "release_plan": {
    "milestones": [
      {
        "stage": "개발",
        "schedule": "2026-12-07 ~ 2026-12-11",
        "owner": "김하나",
        "deliverable": "사내 도서 대여 웹 서비스",
        "completion_criteria": "네 기능의 완료 기준을 모두 통과한다."
      },
      {
        "stage": "출시",
        "schedule": "2026-12-14",
        "owner": "이두리",
        "deliverable": "사내 접속 주소",
        "completion_criteria": "직원이 주소로 접속해 책을 빌리고 반납할 수 있다."
      }
    ],
    "pre_launch_checks": [
      "대여 중인 책이 다시 대여되지 않는지, 반납한 책을 다시 빌릴 수 있는지 확인한다."
    ],
    "post_launch_checks": [
      "3개월 뒤 행방을 모르는 책 수가 0권인지 확인한다."
    ],
    "glossary_and_references": [
      {
        "name": "대여 중",
        "definition": "책에 반납하지 않은 대여 기록이 있는 상태",
        "url": null
      }
    ]
  }
}
```