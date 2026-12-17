import request from '@/utils/request'
import type {
  LoginRequest,
  RegisterRequest,
  LoginResponse,
  User,
  ApiResponse,
  PageResult,
  FoundItem,
  FoundItemRequest,
  ItemIntakeRequest,
  ItemQuestionRequest,
  ItemQueryRequest,
  DropPoint,
  ClaimApply,
  ClaimApplyRequest,
  CreditLog,
  LostNotice,
  LostNoticeRequest,
  LeaderboardVO,
  DisputeVO,
  DisputeCreateRequest,
  DisputeHandleRequest,
  RiskWarningVO,
  DashboardVO,
  ReportVO,
  ReportCreateRequest,
  ReportHandleRequest,
  CertificateVO,
  SysMessage
} from '@/types'

export const authApi = {
  register(data: RegisterRequest) {
    return request.post<any, ApiResponse<LoginResponse>>('/auth/register', data)
  },

  login(data: LoginRequest) {
    return request.post<any, ApiResponse<LoginResponse>>('/auth/login', data)
  },

  logout() {
    return request.post<any, ApiResponse<void>>('/auth/logout')
  },

  getCurrentUser() {
    return request.get<any, ApiResponse<User>>('/auth/me')
  },

  updateProfile(data: { realName?: string; phone?: string; email?: string }) {
    return request.put<any, ApiResponse<User>>('/auth/profile', data)
  },

  updatePassword(data: { oldPassword: string; newPassword: string }) {
    return request.put<any, ApiResponse<void>>('/auth/password', data)
  }
}

export const uploadApi = {
  uploadImage(file: File) {
    const formData = new FormData()
    formData.append('file', file)
    return request.post<any, ApiResponse<string>>('/upload/image', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  }
}

export const foundItemApi = {
  publish(data: FoundItemRequest) {
    return request.post<any, ApiResponse<FoundItem>>('/found-items', data)
  },

  list(params?: ItemQueryRequest) {
    return request.get<any, ApiResponse<PageResult<FoundItem>>>('/found-items', { params })
  },

  listMy(params?: ItemQueryRequest) {
    return request.get<any, ApiResponse<PageResult<FoundItem>>>('/found-items/my', { params })
  },

  getById(id: number | string) {
    return request.get<any, ApiResponse<FoundItem>>(`/found-items/${id}`)
  },

  invalidate(id: number | string) {
    return request.put<any, ApiResponse<void>>(`/found-items/${id}/invalidate`)
  },

  markPlaced(id: number | string) {
    return request.put<any, ApiResponse<void>>(`/found-items/${id}/mark-placed`)
  },

  forwardToNotice(id: number | string, noticeId: number) {
    return request.put<any, ApiResponse<void>>(`/found-items/${id}/forward`, { noticeId })
  },

  archive(id: number | string) {
    return request.put<any, ApiResponse<void>>(`/found-items/${id}/archive`)
  },

  remove(id: number | string) {
    return request.delete<any, ApiResponse<void>>(`/found-items/${id}`)
  }
}

export const dropPointApi = {
  list() {
    return request.get<any, ApiResponse<DropPoint[]>>('/drop-points')
  },

  getById(id: number | string) {
    return request.get<any, ApiResponse<DropPoint>>(`/drop-points/${id}`)
  },

  getPendingItems(id: number | string) {
    return request.get<any, ApiResponse<FoundItem[]>>(`/drop-points/${id}/items`)
  },

  checkItem(id: number | string, data: { itemId: number; checkNote?: string }) {
    return request.put<any, ApiResponse<void>>(`/drop-points/${id}/check`, data)
  },

  /** 点位入库核验：补防伪问题+答案、贵重柜号，物品转公开并把拾获 +1 结算给拾获者 */
  intakeItem(id: number | string, itemId: number | string, data: ItemIntakeRequest) {
    return request.put<any, ApiResponse<string>>(`/drop-points/${id}/items/${itemId}/intake`, data)
  },

  /** 改题：在站公开的招领重新出防伪问题与参考答案（点位负责人或系统管理员） */
  updateQuestion(id: number | string, itemId: number | string, data: ItemQuestionRequest) {
    return request.put<any, ApiResponse<string>>(`/drop-points/${id}/items/${itemId}/question`, data)
  },

  getPendingPickups(id: number | string) {
    return request.get<any, ApiResponse<ClaimApply[]>>(`/drop-points/${id}/pending-pickups`)
  },

  getInventory(id: number | string) {
    return request.get<any, ApiResponse<any[]>>(`/drop-points/${id}/inventory`)
  },

  /** 误领/冒领物品归还入库：待归还(7) → 公开待认领(1)；已定责为损坏的返回 VOIDED 并作废 */
  returnItemIn(id: number | string, itemId: number | string) {
    return request.put<any, ApiResponse<string>>(`/drop-points/${id}/items/${itemId}/return-in`)
  },

  /** 丢失待查(8) → 已找回：重新公开待认领，计时复位 */
  lostRecovered(id: number | string, itemId: number | string) {
    return request.put<any, ApiResponse<string>>(`/drop-points/${id}/items/${itemId}/lost-recovered`)
  },

  /** 丢失待查(8) → 确认丢失：归档结束 */
  lostConfirmed(id: number | string, itemId: number | string) {
    return request.put<any, ApiResponse<string>>(`/drop-points/${id}/items/${itemId}/lost-confirm`)
  },

  /** 失主已取走：找回之后的最后一步，登记实际取走人与交付说明，奖励按件只结算一次 */
  lostTaken(itemId: number | string, data?: { takerUserId?: number | null; takerName?: string; handoverNote?: string }) {
    return request.put<any, ApiResponse<string>>(`/drop-points/lost/${itemId}/taken`, data || {})
  },

  /** 丢失管理清单：all / pending(未找回) / recovered(已找回) / closed(已确认丢失) */
  lostItems(state: 'all' | 'pending' | 'recovered' | 'closed' = 'all') {
    return request.get<any, ApiResponse<any[]>>('/drop-points/lost/list', { params: { state } })
  },

  /** 丢失件认定「站点保管不当」：生成线下赔偿/督办记录，不进学生诚信分 */
  flagSiteCustody(itemId: number | string, description?: string) {
    return request.post<any, ApiResponse<any>>(`/drop-points/lost/${itemId}/liability`, { description })
  },

  /** 站点保管督办清单：不传 status 取全部 */
  siteLiabilities(status?: 0 | 1) {
    return request.get<any, ApiResponse<any[]>>('/drop-points/site-liabilities', {
      params: status === undefined ? {} : { status }
    })
  },

  /** 督办处置完成（站点已说明保管经过、完成赔偿或整改） */
  resolveSiteLiability(id: number | string, description?: string) {
    return request.put<any, ApiResponse<void>>(`/drop-points/site-liabilities/${id}/resolve`, { description })
  },

  /** 无参考答案的在库物品：批量补题入口的清单（待入库 + 在站公开） */
  itemsWithoutAnswer(id: number | string) {
    return request.get<any, ApiResponse<any[]>>(`/drop-points/${id}/items/no-answer`)
  },

  /** 批量补题：一次提交多条 {itemId, claimQuestion, referenceAnswer}，坏行跳过并回报原因 */
  batchUpdateQuestions(
    id: number | string,
    items: Array<{ itemId: number; claimQuestion: string; referenceAnswer: string }>
  ) {
    return request.post<any, ApiResponse<any>>(`/drop-points/${id}/items/batch-question`, { items })
  },

  /** 点位移交：把源站点在库物品整体移交到另一个站点 */
  transferItems(id: number | string, data: { toPointId: number; reason?: string }) {
    return request.post<any, ApiResponse<any>>(`/drop-points/${id}/transfer`, data)
  }
}

export const claimApi = {
  apply(data: ClaimApplyRequest) {
    return request.post<any, ApiResponse<ClaimApply>>('/claims', data)
  },

  listByItem(itemId: number | string, params?: { page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<ClaimApply>>>('/claims', {
      params: { itemId, ...params }
    })
  },

  getById(id: number | string) {
    return request.get<any, ApiResponse<ClaimApply>>(`/claims/${id}`)
  },

  approve(id: number | string) {
    return request.put<any, ApiResponse<void>>(`/claims/${id}/approve`)
  },

  reject(id: number | string, data: { rejectReason?: string }) {
    return request.put<any, ApiResponse<void>>(`/claims/${id}/reject`, data)
  },

  pickup(id: number | string, data?: { pickupPhoto?: string; pickupSignature?: string }) {
    return request.put<any, ApiResponse<void>>(`/claims/${id}/pickup`, data || {})
  },

  cancelPickup(id: number | string) {
    return request.put<any, ApiResponse<void>>(`/claims/${id}/cancel-pickup`)
  },

  listMy(params?: { page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<ClaimApply>>>('/claims/my', { params })
  },

  listForReview(params?: { status?: number; page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<ClaimApply>>>('/claims/review', { params })
  }
}

export const creditApi = {
  getMyCredit() {
    return request.get<any, ApiResponse<number>>('/credits/me')
  },

  getMyLogs(params?: { page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<CreditLog>>>('/credits/logs', { params })
  },

  getLeaderboard(top = 100) {
    return request.get<any, ApiResponse<LeaderboardVO>>('/credits/leaderboard', { params: { top } })
  },

  getCertificate() {
    return request.get<any, ApiResponse<CertificateVO>>('/credits/certificate')
  },

  setLeaderboardSetting(allow: number) {
    return request.put<any, ApiResponse<void>>('/credits/leaderboard-setting', {
      allowLeaderboard: allow
    })
  }
}

export const lostNoticeApi = {
  publish(data: LostNoticeRequest) {
    return request.post<any, ApiResponse<LostNotice>>('/lost-notices', data)
  },

  list(params?: { keyword?: string; category?: string; status?: number; page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<LostNotice>>>('/lost-notices', { params })
  },

  getById(id: number | string) {
    return request.get<any, ApiResponse<LostNotice>>(`/lost-notices/${id}`)
  },

  /** 修改启事；若原为已下架，提交即重新公开 */
  updateNotice(id: number | string, data: LostNoticeRequest) {
    return request.put<any, ApiResponse<LostNotice>>(`/lost-notices/${id}`, data)
  },

  searchByImage(file: File, category?: string) {
    const formData = new FormData()
    formData.append('image', file)
    if (category) formData.append('category', category)
    return request.post<any, ApiResponse<Array<{ item: FoundItem; similarity: number; distance: number }>>>(
      '/lost-notices/search-by-image', formData, { headers: { 'Content-Type': 'multipart/form-data' } }
    )
  },

  forward(id: number | string, data: { itemId: number; answer: string }) {
    return request.post<any, ApiResponse<ClaimApply>>(`/lost-notices/${id}/forward`, data)
  },

  matches(id: number | string) {
    return request.get<any, ApiResponse<Array<{ itemId: number; title: string; category: string; images: string[] | null; foundLocation: string; itemStatus: number; claimQuestion: string }>>>(`/lost-notices/${id}/matches`)
  },

  forwardedItems(id: number | string) {
    return request.get<any, ApiResponse<FoundItem[]>>(`/lost-notices/${id}/forwarded-items`)
  },

  close(id: number | string) {
    return request.put<any, ApiResponse<void>>(`/lost-notices/${id}/close`)
  },

  remove(id: number | string) {
    return request.delete<any, ApiResponse<void>>(`/lost-notices/${id}`)
  }
}

export const disputeApi = {
  create(data: DisputeCreateRequest) {
    return request.post<any, ApiResponse<DisputeVO>>('/disputes', data)
  },

  listMy(params?: { page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<DisputeVO>>>('/disputes/my', { params })
  },

  getById(id: number | string) {
    return request.get<any, ApiResponse<DisputeVO>>(`/disputes/${id}`)
  },

  list(params?: { disputeType?: string; status?: number; page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<DisputeVO>>>('/disputes', { params })
  },

  handle(id: number | string, data: DisputeHandleRequest) {
    return request.put<any, ApiResponse<void>>(`/disputes/${id}/handle`, data)
  },

  /** 站点管理员：本点位相关工单（只读事实，不含定责） */
  listForPoint(params?: { disputeType?: string; status?: number; page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<DisputeVO>>>('/disputes/point', { params })
  },

  /** 站点管理员：回填现场情况；传 verdict 表示当场给出结论（工单转「待积分处置」） */
  pointCheck(id: number | string, note: string, verdict?: string) {
    return request.put<any, ApiResponse<void>>(`/disputes/${id}/point-check`, verdict ? { note, verdict } : { note })
  },

  /** 系统管理员：站点出结论后执行积分，EXECUTE 按结论 / ADJUST 按勾选项 / REJECT 打回站点 */
  applyCredit(id: number | string, data: { action: 'EXECUTE' | 'ADJUST' | 'REJECT'; rollbackItems?: string[]; itemDispose?: string; note: string }) {
    return request.put<any, ApiResponse<void>>(`/disputes/${id}/credit-apply`, data)
  },

  /** 系统管理员：手动触发站点回填 SLA 催办（定时任务每小时也跑一次） */
  escalate() {
    return request.post<any, ApiResponse<number>>('/disputes/escalate')
  }
}

export const riskControlApi = {
  getWarnings() {
    return request.get<any, ApiResponse<RiskWarningVO[]>>('/admin/risk-control/warnings')
  },

  getCollusion() {
    return request.get<any, ApiResponse<RiskWarningVO[]>>('/admin/risk-control/collusion')
  },

  getClaimRate() {
    return request.get<any, ApiResponse<RiskWarningVO[]>>('/admin/risk-control/claim-rate')
  },

  getDuplicateImages() {
    return request.get<any, ApiResponse<RiskWarningVO[]>>('/admin/risk-control/duplicates')
  }
}

export interface CameraLog {
  id: number
  dropPointId: number
  dropPointName: string
  itemId: number | null
  itemTitle: string | null
  applyReason: string
  applicantName: string
  timeRangeStart: string
  timeRangeEnd: string
  status: number
  resultNote: string | null
  handlerName: string | null
  handledAt: string | null
  createdAt: string
}

export const cameraLogAdminApi = {
  list(params: { status?: number; dropPointId?: number; itemId?: number; page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<CameraLog>>>('/admin/camera-logs', { params })
  },
  /** 站点管理员：本点位相关 / 本人发起的调取申请与审批进度 */
  mine(params: { status?: number; page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<CameraLog>>>('/admin/camera-logs/mine', { params })
  },
  create(data: { dropPointId: number; itemId?: number; applyReason: string; timeRangeStart: string; timeRangeEnd: string }) {
    return request.post<any, ApiResponse<CameraLog>>('/admin/camera-logs', data)
  },
  handle(id: number, data: { status: number; resultNote: string }) {
    return request.put<any, ApiResponse<void>>(`/admin/camera-logs/${id}`, data)
  }
}

export const adminApi = {
  getDashboard() {
    return request.get<any, ApiResponse<DashboardVO>>('/admin/dashboard')
  },

  listUsers(params?: { keyword?: string; role?: string; status?: number; page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<User>>>('/admin/users', { params })
  },

  adjustCredit(userId: number | string, data: { newScore: number; reason: string }) {
    return request.put<any, ApiResponse<void>>(`/admin/users/${userId}/credit`, data)
  },

  userCreditLogs(userId: number | string) {
    return request.get<any, ApiResponse<any>>(`/admin/users/${userId}/credit-logs`)
  },

  /** type=CLAIM 提醒点位负责人审认领（无负责人的站点兜底给拾获者）；type=DISPUTE 提醒点位负责人处理工单 */
  remindPending(type: 'CLAIM' | 'DISPUTE') {
    return request.post<any, ApiResponse<number>>('/admin/remind-pending', null, { params: { type } })
  },

  /** 物品详情的管理员视图：只催办这一件的点位负责人 */
  remindItemClaims(itemId: number | string) {
    return request.post<any, ApiResponse<number>>(`/admin/items/${itemId}/remind-claims`)
  },

  /** 手动跑一次丢失件巡检：3 天催办 / 30 天归档 / 取走后 7 天归档（演示与补跑用） */
  lostSweep() {
    return request.post<any, ApiResponse<any>>('/admin/lost/sweep')
  },

  getExpireWarnings() {
    return request.get<any, ApiResponse<any[]>>('/admin/expire-warnings')
  }
}

export const reportApi = {
  create(data: ReportCreateRequest) {
    return request.post<any, ApiResponse<ReportVO>>('/reports', data)
  },

  listMyReports(params?: { page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<ReportVO>>>('/reports/my', { params })
  },
  list(params?: { status?: number; reportType?: string; page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<ReportVO>>>('/admin/reports', { params })
  },

  handle(id: number | string, data: ReportHandleRequest) {
    return request.put<any, ApiResponse<void>>(`/admin/reports/${id}/handle`, data)
  }
}


export const archiveApi = {
  listItems(params: any = {}) {
    return request.get<any, ApiResponse<any[]>>('/admin/archive/items', { params })
  }
}

export const moderationApi = {
  takedownItem(id: number | string, reason: string) {
    return request.put<any, ApiResponse<void>>(`/admin/items/${id}/takedown`, { reason })
  },
  takedownNotice(id: number | string, reason: string) {
    return request.put<any, ApiResponse<void>>(`/admin/notices/${id}/takedown`, { reason })
  },
  appealItem(id: number | string, reason: string) {
    return request.post<any, ApiResponse<void>>(`/items/${id}/appeal`, { reason })
  },
  appealNotice(id: number | string, reason: string) {
    return request.post<any, ApiResponse<void>>(`/notices/${id}/appeal`, { reason })
  },
  myTakedowns() {
    return request.get<any, ApiResponse<{ items: any[]; notices: any[] }>>('/my-takedowns')
  },
  listAppeals() {
    return request.get<any, ApiResponse<{ items: FoundItem[]; notices: LostNotice[] }>>('/admin/appeals')
  },
  handleItemAppeal(id: number | string, approved: boolean) {
    return request.put<any, ApiResponse<void>>(`/admin/items/${id}/appeal`, { approved })
  },
  handleNoticeAppeal(id: number | string, approved: boolean) {
    return request.put<any, ApiResponse<void>>(`/admin/notices/${id}/appeal`, { approved })
  }
}

export const dropPointAdminApi = {
  create(data: Partial<DropPoint>) {
    return request.post<any, ApiResponse<DropPoint>>('/drop-points', data)
  },

  update(id: number | string, data: Partial<DropPoint>) {
    return request.put<any, ApiResponse<DropPoint>>(`/drop-points/${id}`, data)
  },

  delete(id: number | string) {
    return request.delete<any, ApiResponse<void>>(`/drop-points/${id}`)
  }
}

/** 丢失档案：判丢时自动开档，这里查、补录失主、按档案再通知、登记取走 */
export const lostRecordApi = {
  get(itemId: number | string) {
    return request.get<any, ApiResponse<any>>(`/lost-records/${itemId}`)
  },

  update(itemId: number | string, data: {
    ownerUserId?: number | null
    ownerName?: string | null
    ownerPhone?: string | null
    contactChannel?: string
    ownerNote?: string | null
  }) {
    return request.put<any, ApiResponse<any>>(`/lost-records/${itemId}`, data)
  },

  notify(itemId: number | string) {
    return request.post<any, ApiResponse<any>>(`/lost-records/${itemId}/notify`)
  },

  /** 失主候选搜索：按用户名 / 姓名 */
  searchOwners(keyword: string) {
    return request.get<any, ApiResponse<any[]>>('/lost-records/owners', { params: { keyword } })
  },

  /** 我的丢失：我作为失主的全部档案 */
  mine() {
    return request.get<any, ApiResponse<any[]>>('/lost-records/mine')
  },

  /** 失主自己补录丢失经过（只有本人名下档案可写） */
  updateSelf(itemId: number | string, data: {
    selfLostAt?: string | null
    selfLostPlace?: string | null
    selfLostDesc?: string | null
  }) {
    return request.put<any, ApiResponse<any>>(`/lost-records/${itemId}/self`, data)
  }
}

export const chatApi = {
  threads() {
    return request.get<any, ApiResponse<any[]>>('/chat/threads')
  },

  list(params: { disputeId?: number | null; itemId?: number | null }) {
    return request.get<any, ApiResponse<any[]>>('/chat/messages', { params })
  },

  send(data: { disputeId?: number | null; itemId?: number | null; content: string }) {
    return request.post<any, ApiResponse<any>>('/chat/messages', data)
  }
}

export const messageApi = {
  list(params?: { page?: number; size?: number }) {
    return request.get<any, ApiResponse<PageResult<SysMessage>>>('/messages', { params })
  },

  unreadCount() {
    return request.get<any, ApiResponse<{ count: number }>>('/messages/unread-count')
  },

  markRead(id: number | string) {
    return request.put<any, ApiResponse<void>>(`/messages/${id}/read`)
  },

  markAllRead() {
    return request.put<any, ApiResponse<void>>('/messages/read-all')
  }
}
