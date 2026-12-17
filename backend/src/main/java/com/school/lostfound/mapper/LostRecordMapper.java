package com.school.lostfound.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.school.lostfound.entity.LostRecord;
import org.apache.ibatis.annotations.Mapper;

@Mapper
public interface LostRecordMapper extends BaseMapper<LostRecord> {
}