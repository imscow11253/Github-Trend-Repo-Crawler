# Feature Specification: GitHub Trending Repository Discord Scheduler

**Feature Branch**: `001-trend-discord-scheduler`
**Created**: 2026-07-12
**Status**: Draft
**Input**: User description: "github에서 현재 인기 많은 레포지토리를 읽어와서 나한테 discord 알림으로 정리해서 보내주는 스케쥴러를 만들고 싶어. github trend 페이지에서 읽어오면 되고, 각 레포 별로 readme를 읽어서 어떤 프로젝트인지 간단하게 요약해주었으면 좋겠어."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 매일 트렌딩 알림 수신 (Priority: P1)

사용자는 매일 정해진 시간에 Discord 채널에서 GitHub 트렌딩 레포지토리 목록을 자동으로 받아본다. 각 레포지토리는 이름, 스타 수, 주요 언어, 간단한 설명이 포함된 읽기 쉬운 형식으로 정리되어 있다.

**Why this priority**: 가장 핵심 기능. 이것만 동작해도 사용자가 트렌딩 레포를 편하게 파악할 수 있는 MVP가 완성된다.

**Independent Test**: 스케줄러를 수동으로 실행하면 Discord 채널에 트렌딩 레포 목록 메시지가 전송되는지 확인한다.

**Acceptance Scenarios**:

1. **Given** 스케줄러가 실행되면, **When** GitHub 트렌딩 페이지에서 레포 목록을 가져오면, **Then** 최소 5개 이상의 트렌딩 레포 정보가 Discord 메시지로 전송된다.
2. **Given** Discord 웹훅이 올바르게 설정되어 있으면, **When** 스케줄러가 설정한 시간에 도달하면, **Then** 알림이 자동으로 전송된다.
3. **Given** GitHub 트렌딩 페이지에 접근할 수 없으면, **When** 스케줄러가 실행되면, **Then** 오류를 기록하고 알림 전송을 건너뛴다.

---

### User Story 2 - README 기반 프로젝트 요약 포함 (Priority: P2)

각 트렌딩 레포지토리의 알림 메시지에 해당 프로젝트가 무엇을 하는지 2~3문장으로 요약된 내용이 포함된다. 사용자는 링크를 직접 열지 않아도 프로젝트의 목적을 바로 이해할 수 있다.

**Why this priority**: P1 이후 가장 중요한 부가가치. 요약 없이는 레포 이름만 봐서는 무슨 프로젝트인지 알기 어렵다.

**Independent Test**: 특정 레포지토리 URL을 입력했을 때 README를 읽어 2~3문장 요약이 반환되는지 단독으로 확인한다.

**Acceptance Scenarios**:

1. **Given** 트렌딩 레포가 공개 README를 보유하면, **When** 스케줄러가 실행되면, **Then** Discord 메시지에 해당 레포의 2~3문장 요약이 포함된다.
2. **Given** 트렌딩 레포에 README가 없거나 비어 있으면, **When** 스케줄러가 실행되면, **Then** "README 없음"으로 표시하고 나머지 정보는 정상 전송된다.

---

### User Story 3 - 스케줄 설정 (Priority: P3)

사용자는 알림을 받을 시간대와 빈도를 설정 파일을 통해 변경할 수 있다. 예를 들어 매일 오전 8시, 또는 매주 월요일로 변경할 수 있다.

**Why this priority**: 편의 기능. P1, P2가 완성된 후 설정 유연성을 추가한다.

**Independent Test**: 설정 파일의 스케줄 값을 변경한 후 재실행하면 변경된 일정으로 스케줄러가 동작하는지 확인한다.

**Acceptance Scenarios**:

1. **Given** 사용자가 설정 파일에서 실행 시간을 변경하면, **When** 스케줄러가 시작되면, **Then** 변경된 시간에 따라 알림이 전송된다.

---

### Edge Cases

- GitHub 트렌딩 페이지 구조가 변경되어 파싱에 실패하면 어떻게 처리하는가?
- Discord 웹훅이 잘못 설정되거나 만료된 경우 오류를 어떻게 알리는가?
- 트렌딩 레포의 README가 매우 길 경우 요약을 어떻게 처리하는가?
- 네트워크 오류로 일부 레포의 README 조회에 실패하면 해당 레포는 어떻게 처리하는가?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 시스템은 GitHub 트렌딩 페이지에서 상위 10개 레포지토리 정보(이름, URL, 스타 수, 언어, 간략 설명)를 가져와야 한다.
- **FR-002**: 시스템은 각 레포지토리의 공개 README를 읽어 2~3문장의 간결한 요약을 생성해야 한다.
- **FR-003**: 시스템은 수집된 정보를 읽기 쉬운 포맷으로 정리하여 Discord 웹훅을 통해 전송해야 한다.
- **FR-004**: 시스템은 설정된 스케줄(기본: 매일 오전 9시)에 자동으로 실행되어야 한다.
- **FR-005**: 시스템은 Discord 웹훅 URL과 스케줄 시간을 설정 파일을 통해 구성할 수 있어야 한다.
- **FR-006**: 시스템은 각 실행 결과(성공/실패)를 로그로 기록해야 한다.
- **FR-007**: 개별 레포의 README 조회 실패 시 해당 레포는 "요약 불가"로 표시하고 나머지는 정상 전송해야 한다.

### Key Entities

- **TrendingRepository**: 레포 이름, GitHub URL, 스타 수, 주요 언어, 원본 간략 설명, README 요약
- **DiscordMessage**: 메시지 제목, 레포 목록, 전송 시각
- **SchedulerConfig**: 웹훅 URL, 실행 스케줄(cron 형식), 가져올 레포 개수

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 스케줄러가 설정된 시간에 ±1분 이내에 자동으로 실행되어 Discord 알림을 전송한다.
- **SC-002**: 각 레포지토리에 대해 2~3문장의 요약이 Discord 메시지에 포함된다.
- **SC-003**: Discord 메시지는 레포별로 구분되어 10개 이상의 레포 정보를 한눈에 파악할 수 있게 포맷된다.
- **SC-004**: 개별 레포 오류가 발생해도 나머지 레포 정보는 정상적으로 전송된다 (부분 실패 허용).
- **SC-005**: 설정 파일만 수정하면 재배포 없이 스케줄과 웹훅 URL을 변경할 수 있다.

## Assumptions

- 사용자는 Discord 서버와 웹훅 URL을 이미 보유하고 있다.
- GitHub 트렌딩 레포지토리는 웹 스크래핑으로 가져온다 (GitHub 공식 API는 트렌딩 엔드포인트를 제공하지 않음).
- 트렌딩 레포는 기본적으로 오늘의 상위 10개를 대상으로 한다.
- 알림은 기본적으로 매일 오전 9시(한국 표준시)에 1회 전송된다.
- README 요약은 README 전체 텍스트 중 도입부(서두 단락)를 기반으로 생성한다.
- GitHub의 공개 레포지토리 README는 인증 없이 접근 가능하다.
- 스케줄러는 항상 켜져 있는 서버(또는 로컬 머신)에서 실행된다고 가정한다.
