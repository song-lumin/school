# -*- coding: utf-8 -*-
"""FeedbackView：被下架内容可「修改重提」（寻物启事）"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\FeedbackView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

# 1 提示文案
old = '''        <el-alert type="info" :closable="false" style="margin-bottom: 12px"
          title="以下是您发布的、被管理员下架的内容。如认为下架有误，可提交申诉，管理员审核通过后将恢复公开。" />'''
new = '''        <el-alert type="info" :closable="false" style="margin-bottom: 12px"
          title="这里是你自己删掉、或被管理员下架的启事与招领帖。寻物启事改好内容点「修改重提」就会回到进行中；认为下架有误也可以申诉。" />'''
assert t.count(old) == 1
t = t.replace(old, new)

# 2 操作列加修改重提
old = '''          <el-table-column label="操作" width="120" fixed="right">
            <template #default="{ row }">
              <el-button v-if="!row.appealStatus || row.appealStatus === 0 || row.appealStatus === 3"
                link type="primary" @click="openAppealDialog(row)">申诉</el-button>
              <span v-else style="color: #909399">—</span>
            </template>
          </el-table-column>'''
new = '''          <el-table-column label="操作" width="230" fixed="right">
            <template #default="{ row }">
              <el-button v-if="row._type === 'notice'" link type="success" @click="openEditDialog(row)">
                修改重提
              </el-button>
              <el-button v-if="!row.appealStatus || row.appealStatus === 0 || row.appealStatus === 3"
                link type="primary" @click="openAppealDialog(row)">申诉</el-button>
              <span v-else style="color: #909399">—</span>
            </template>
          </el-table-column>'''
assert t.count(old) == 1
t = t.replace(old, new)

# 3 编辑弹窗
old = '''      <template #footer>
        <el-button @click="appealDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitAppeal">提交申诉</el-button>
      </template>
    </el-dialog>
  </div>
</template>'''
new = '''      <template #footer>
        <el-button @click="appealDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitAppeal">提交申诉</el-button>
      </template>
    </el-dialog>

    <!-- 修改并重新提交（寻物启事） -->
    <el-dialog v-model="editVisible" title="修改启事并重新提交" width="560px">
      <el-form label-width="88px">
        <el-form-item label="标题" required>
          <el-input v-model="editForm.title" maxlength="200" show-word-limit />
        </el-form-item>
        <el-form-item label="分类" required>
          <el-select v-model="editForm.category" style="width: 100%">
            <el-option v-for="c in NOTICE_CATEGORIES" :key="c" :label="c" :value="c" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="editForm.description" type="textarea" :rows="3" maxlength="500" show-word-limit />
        </el-form-item>
        <el-form-item label="丢失地点" required>
          <el-input v-model="editForm.lostLocation" maxlength="100" />
        </el-form-item>
        <el-form-item label="丢失时间">
          <el-date-picker v-model="editForm.lostTime" type="datetime" style="width: 100%"
            value-format="YYYY-MM-DDTHH:mm:ss" placeholder="大概时间即可" />
        </el-form-item>
        <el-form-item label="联系方式" required>
          <el-input v-model="editForm.contactInfo" maxlength="200" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" :loading="editing" @click="submitEdit">提交并重新公开</el-button>
      </template>
    </el-dialog>
  </div>
</template>'''
assert t.count(old) == 1
t = t.replace(old, new)

# 4 import
old = "import { disputeApi, claimApi, foundItemApi, reportApi, moderationApi } from '@/api'"
new = "import { disputeApi, claimApi, foundItemApi, reportApi, moderationApi, lostNoticeApi } from '@/api'"
assert t.count(old) == 1
t = t.replace(old, new)

# 5 脚本
anchor = """// 被下架申诉
const takedownList = ref<any[]>([])"""
assert t.count(anchor) == 1
script = """// 修改并重新提交（寻物启事）
const NOTICE_CATEGORIES = ['电子产品', '证件卡类', '钥匙', '书籍资料', '衣物', '饰品', '生活用品', '其他']
const editVisible = ref(false)
const editRow = ref<any>(null)
const editing = ref(false)
const editForm = ref<any>({})

const openEditDialog = (row: any) => {
  editRow.value = row
  editForm.value = {
    title: row.title || '',
    category: row.category || '',
    description: row.description || '',
    lostLocation: row.lostLocation || '',
    lostTime: (row.lostTime || '').slice(0, 19),
    contactInfo: row.contactInfo || ''
  }
  editVisible.value = true
}

const submitEdit = async () => {
  const f = editForm.value
  if (!f.title?.trim() || !f.category || !f.lostLocation?.trim() || !f.contactInfo?.trim()) {
    ElMessage.warning('标题、分类、丢失地点、联系方式都要填')
    return
  }
  editing.value = true
  try {
    await lostNoticeApi.updateNotice(editRow.value.id, {
      title: f.title.trim(),
      category: f.category,
      description: f.description || undefined,
      lostLocation: f.lostLocation.trim(),
      lostTime: f.lostTime || undefined,
      contactInfo: f.contactInfo.trim()
    })
    ElMessage.success('已修改并重新提交，这条回到「进行中」')
    editVisible.value = false
    await loadTakedowns()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '提交失败')
  } finally {
    editing.value = false
  }
}

// 被下架申诉
const takedownList = ref<any[]>([])"""
t = t.replace(anchor, script)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('feedback patched')
