#----------------------------------------------------------------------------------------------------
#  U S E F U L   V A R I A B L E S
#----------------------------------------------------------------------------------------------------
export NTHREADS=$KRAKEN_CONDOR_NCPUS
if [ ".$NTHREADS" == "." ]
then
  echo " WARNING - KRAKEN_CONDOR_NCPUS is not set. Use 2 threads."
  export NTHREADS=2
fi
#----------------------------------------------------------------------------------------------------
#  U S E F U L   F U N C T I O N S
#----------------------------------------------------------------------------------------------------
#
# info on era and conditions are summarized at:
#     https://gitlab.cern.ch/cms-nanoAOD/nanoaod-doc/-/wikis/Releases/NanoAODv9
#
function customise {
  # provide string for the customise command

  # read command line parameters
  version="$1"
  cmssw="$2"
  dataset="$3"

  if   [ "$version" == "501" ]
  then
      echo "PhysicsTools/NanoAOD/nano_cff.nanoAOD_customizeBxToMuMu \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
  elif [ "$version" == "502" ] || [ "$version" == "503" ] || [ "$version" == "504" ] || [ "$version" == "505" ] || [ "$version" == "506" ] 
  then
    echo "Bmm5/NanoAOD/nano_cff.nanoAOD_customizeBxToMuMu \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
  elif [ "$version" == "507" ] || [ "$version" == "508" ] || [ "$version" == "509" ] || [ "$version" == "510" ]
  then
    echo "Bmm5/NanoAOD/nano_cff.nanoAOD_customizeBxToMuMu --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeV0ForMuonFake \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
  elif [ "$version" == "511" ] || [ "$version" == "512" ] || [ "$version" == "513" ] || [ "$version" == "514" ] || [ "$version" == "515" ] || [ "$version" == "516" ] || [ "$version" == "517" ] || [ "$version" == "518" ]
  then
    echo "Bmm5/NanoAOD/nano_cff.nanoAOD_customizeBxToMuMu --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeV0ForMuonFake --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeBmmMuonId \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
  elif [ "$version" == "519" ] || [ "$version" == "520" ]
  then
    echo "Bmm5/NanoAOD/nano_cff.nanoAOD_customizeDileptonPlusX --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeV0ForMuonFake --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeBmmMuonId \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
  elif [ "$version" == "521" ] || [ "$version" == "522" ] || [ "$version" == "523" ]
  then
      echo "Bmm5/NanoAOD/nano_cff.nanoAOD_customizeDileptonPlusX --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeV0ForMuonFake --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeBmmMuonId \
            --customise PhysicsTools/NanoAOD/V10/nano_cff.nanoAOD_customizeV10 \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
  elif [ "$version" == "524" ] || [ "$version" == "525" ]
  then
      echo "Bmm5/NanoAOD/nano_cff.nanoAOD_customizeDileptonPlusX --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeV0ForMuonFake --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeBmmMuonId --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_keepLowPtMuons \
            --customise PhysicsTools/NanoAOD/V10/nano_cff.nanoAOD_customizeV10 \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
  elif [ "$version" == "526" ] || [ "$version" == "527" ] || [ "$version" == "528" ] || [ "$version" == "529" ] || [ "$version" == "530" ]
  then
      echo "Bmm5/NanoAOD/nano_cff.nanoAOD_customizeDileptonPlusX --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeV0ForMuonFake --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeBmmMuonId --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_keepLowPtMuons \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
  elif [ "$version" == "531" ] || [ "$version" == "532" ] || [ "$version" == "533" ] || [ "$version" == "534" ]
  then
      echo "Bmm5/NanoAOD/nano_cff.nanoAOD_customizeDileptonPlusX --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeV0ForMuonFake --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeBmmMuonId \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
  elif [ "$version" == "535" ] || [ "$version" == "536" ] || [ "$version" == "537" ]
  then
      if [ "`echo $dataset | grep +Run2022`" != "" ] || [ "`echo $dataset | grep +Run3Summer22MiniAODv3`" != "" ] 
      then
	echo "Bmm5/NanoAOD/nano_cff.nanoAOD_customizeDileptonPlusX --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeV0ForMuonFake --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeBmmMuonId --customise=Bmm5/NanoAOD/nano_cff.run3_nanoAOD_124 \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
      else
	echo "Bmm5/NanoAOD/nano_cff.nanoAOD_customizeDileptonPlusX --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeV0ForMuonFake --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeBmmMuonId \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
      fi
  elif [ "$version" == "G00" ] || [ "$version" == "G01" ]
  then
    echo "Diffractive/NanoAOD/nano_cff.nanoAOD_customizeDiffractive \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
  elif [ "$version" == "A00" ] || [ "$version" == "A01" ] || [ "$version" == "A02" ]
  then
    echo "PhysicsTools/SUEPNano/nano_suep_cff.SUEPNano_customize \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
    
  elif [ "$version" == "D00" ] || [ "$version" == "D01" ] || [ "$version" == "D02" ] || [ "$version" == "D03" ] || [ "$version" == "D04" ] || [ "$version" == "D06" ]
  then
    echo "Hrare/NanoAOD/nano_cff.nanoAOD_customizeMesons \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
    
  elif [ "$version" == "D05" ] || [ "$version" == "D07" ] || [ "$version" == "D08" ]
  then
    echo "Hrare/NanoAOD/nano_cff.nanoAOD_customizeMesons_Run3 \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
  else
    echo "Bmm5/NanoAOD/nano_cff.nanoAOD_customizeBxToMuMu --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeV0ForMuonFake --customise=Bmm5/NanoAOD/nano_cff.nanoAOD_customizeBmmMuonId \
            --customise_commands=\"process.add_(cms.Service('InitRootHandlers',EnableIMT=cms.untracked.bool(False)))\""
  fi
}

function era {
  # provide string for the era given a dataset to process

  # read command line parameters
  dataset=`echo $1 |sed -e 's#^/##' -e 's#/#+#'`
  cmssw="$2"

  if [ "`echo $dataset | grep SIM$`" != "" ]   # this dataset is MC
  then
      era_mc $dataset $cmssw
  else                                         # this dataset is data
      era_data $dataset $cmssw
  fi
}
  
function era_data {
  # provide string for the era given a dataset to process

  # read command line parameters
  dataset=`echo $1 |sed -e 's#^/##' -e 's#/#+#'`
  cmssw="$2"

  # nanodf/G01: 2026 data with the 2026 era, so data gets the same NanoAOD content as the 2026
  # MC (era Run3 lacks run3_nanoAOD_2025: muons above 3 instead of 2 GeV). CONFIG and VERSION
  # are set by releaseKraken.sh; nanodf/G00 keeps the settings it ran with.
  if [ "$CONFIG" == "nanodf" ] && [ "$VERSION" == "G01" ] && [ "`echo $dataset | grep +Run2026`" != "" ]
  then
    echo Run3_2026
    return
  fi

  if [  "`echo $cmssw | grep ^1[56]_`" != "" ]
  then
    if   [ "`echo $dataset | grep +Run202[2-4]`" != "" ] 
    then
      echo Run3,run3_nanoAOD_pre142X
      return
    elif [ "`echo $dataset | grep +Run2025`" != "" ] 
    then
      echo Run3
      return
    elif [ "`echo $dataset | grep +Run2026`" != "" ] 
    then
      echo Run3
      return
    fi
  else
    if   [ "`echo $dataset | grep +Run2016`" != "" ]
    then
      if   [ "`echo $dataset | grep _HIPM_UL2016`" != "" ]
      then
        echo Run2_2016_HIPM,run2_nanoAOD_106Xv2
        return
      elif [ "`echo $dataset | grep _UL2016`" != "" ]
      then
        echo Run2_2016,run2_nanoAOD_106Xv2
        return
      else
        echo Run2_2016,run2_nanoAOD_94X2016
        return
      fi
    elif [ "`echo $dataset | grep +Run2017`" != "" ]
    then
      if [ "`echo $dataset | grep _UL2017`" != "" ]
      then
        echo Run2_2017,run2_nanoAOD_106Xv2
        return
      else
        echo Run2_2017,run2_nanoAOD_94XMiniAODv2
        return
      fi
    elif [ "`echo $dataset | grep +Run2018`" != "" ]
    then
      if   [ "`echo $dataset | grep UL2017`" != "" ]
      then
        echo Run2_2018,run2_nanoAOD_106Xv2
        return
      elif [ "`echo $dataset | grep UL2018`" != "" ]
      then
        echo Run2_2018,run2_nanoAOD_106Xv2
        return
      fi
    elif  [ "`echo $dataset | grep +Run2022`" != "" ]
    then
      echo Run3,run3_nanoAOD_124
      return
    elif [ "`echo $dataset | grep +Run2023`" != "" ]
    then
      echo Run3
      return
    elif [ "`echo $dataset | grep +Run2024`" != "" ]
    then
      echo Run3
      return
    elif [ "`echo $dataset | grep +Run2025`" != "" ]
    then
      echo Run3
      return
    else
      echo UNKNOWN
      return
    fi
  fi
}
  
function era_mc {
  # provide string for the era given a dataset to process

  # read command line parameters
  dataset=`echo $1 |sed -e 's#^/##' -e 's#/#+#'`
  cmssw="$2"

  #  GJets_HT-600ToInf_TuneCP5_13TeV-madgraphMLM-pythia8+RunIISummer20UL16NanoAODv2-106X_mcRun2_asymptotic_v15-v1+NANOAODSIM

  # 2026 low-pileup campaigns (nanodf/G00, CMSSW 16): matched by campaign, ahead of the release logic
  if   [ "`echo $dataset | grep +RunIII2026LowPUSummer26MiniAODv6`" != "" ]
  then
    echo Run3_2026
    return
  elif [ "`echo $dataset | grep +Run3Winter26MiniAODv6`" != "" ]
  then
    echo Run3_2025
    return
  fi

  if   [  "`echo $cmssw | grep ^15_`" != "" ]
  then
    if   [ "`echo $dataset | grep +RunIII2024Summer24MiniAODv6`" != "" ]
    then
      echo Run3_2024
      return
    elif [ "`echo $dataset | grep +RunIII2024Summer24MiniAOD`" != "" ]
    then
      echo Run3_2024,run3_nanoAOD_pre142X
      return
    elif [ "`echo $dataset | grep +Run3Summer23BPixMiniAODv4`" != "" ]
    then
      echo Run3_2023,run3_nanoAOD_pre142X
      return
    elif [ "`echo $dataset | grep +Run3Summer23MiniAODv4`" != "" ]
    then
      echo Run3_2023,run3_nanoAOD_pre142X
      return
    elif [ "`echo $dataset | grep +Run3Summer22EEMiniAODv4`" != "" ]
    then
      echo Run3,run3_nanoAOD_pre142X
      return
    elif [ "`echo $dataset | grep +Run3Summer22MiniAODv4`" != "" ]
    then
      echo Run3,run3_nanoAOD_pre142X
      return
    elif [ "`echo $dataset | grep +Run3Summer22MiniAODv3`" != "" ]
    then
      echo Run3,run3_nanoAOD_pre142X
      return
    elif [ "`echo $dataset | grep +RunIISummer20UL18MiniAODv2`" != "" ]
    then
      echo Run2_2018,run2_nanoAOD_106Xv2
      return
    else
      echo UNKNOWN
      return
    fi
  else
    if   [ "`echo $dataset | grep +RunIISummer..UL16....AODv2`" != "" ]
    then
      echo Run2_2016,run2_nanoAOD_106Xv2
      return
    elif [ "`echo $dataset | grep +RunIISummer..UL16....AOD`" != "" ]
    then
      echo Run2_2016,run2_nanoAOD_106Xv1
      return
    elif [ "`echo $dataset | grep +RunIISummer..UL17....AODv2`" != "" ]
    then
      echo Run2_2017,run2_nanoAOD_106Xv2
      return
    elif [ "`echo $dataset | grep +RunIISummer..UL17....AOD`" != "" ]
    then
      echo Run2_2017,run2_nanoAOD_106Xv1
      return
    elif [ "`echo $dataset | grep +RunIISummer..UL18....AODv2`" != "" ]
    then
      echo Run2_2018,run2_nanoAOD_106Xv2
      return
    elif [ "`echo $dataset | grep +RunIISummer..UL18....AOD`" != "" ]
    then
      echo Run2_2018,run2_nanoAOD_106Xv1
      return
    
    elif [ "`echo $dataset | grep +RunIISummer16`" != "" ]
    then
      if [ "`echo $dataset | grep MiniAODv2`" != "" ]
      then
        echo Run2_2016,run2_miniAOD_80XLegacy
        return
      else
        echo Run2_2016,run2_nanoAOD_94X2016
        return
      fi
    elif [ "`echo $dataset | grep +RunIIFall17`" != "" ]
    then
      echo Run2_2017,run2_nanoAOD_94XMiniAODv2
      return
    elif [ "`echo $dataset | grep +RunIIAutumn18`" != "" ]
    then
      echo Run2_2018,run2_nanoAOD_102Xv1
      return
    elif [ "`echo $dataset | grep SUEP`" != "" ]
    then
      echo Run2_2018,run2_nanoAOD_102Xv1
      return
    elif  [ "`echo $dataset | grep +Run3Summer22`" != "" ]
    then
      if   [ "`echo $dataset | grep MiniAODv3`" != "" ]
      then
        echo Run3,run3_nanoAOD_124
        return
      else
        echo Run3
        return
      fi
    elif [ "`echo $dataset | grep +Run3Summer23BPixMiniAODv4`" != "" ]
    then
      echo Run3_2023
    elif [ "`echo $dataset | grep +Run3Summer23MiniAODv4`" != "" ]
    then
      echo Run3_2023
    elif [ "`echo $dataset | grep +Run3Summer23`" != "" ]
    then
      echo Run3_2023
    elif [ "`echo $dataset | grep +RunIII2024Summer`" != "" ]
    then
      echo Run3_2024
    else
      echo UNKNOWN
      return
    fi
  fi
}

function conditions {
  # provide string for the conditions given a dataset to process
  dataset=`echo $1 |sed -e 's#^/##' -e 's#/#+#'`
  cmssw="$2"

  if [ "`echo $dataset | grep SIM$`" != "" ]   # this dataset is MC
  then
      conditions_mc $dataset $cmssw
  else                                         # this dataset is data
      conditions_data $dataset $cmssw
  fi
}

function conditions_data {
  # provide string for the conditions given a dataset to process
  dataset=`echo $1 |sed -e 's#^/##' -e 's#/#+#'`
  cmssw="$2"

  # nanodf/G01: 2026 data with the GT PromptReco used. auto:run3_data_prompt is
  # 160X_dataRun3_Prompt_frozen260223_v1 (frozen before 2026 data taking) up to at least 16_0_11;
  # its AK8 JECs scale some forward jets to ~0, which crashed 317 nanodf/G00 jobs in
  # LeptonInJetProducer. nanodf/G00 keeps the settings it ran with.
  if [ "$CONFIG" == "nanodf" ] && [ "$VERSION" == "G01" ] && [ "`echo $dataset | grep +Run2026`" != "" ]
  then
    echo 160X_dataRun3_Prompt_v1
    return
  fi
  
  if [  "`echo $cmssw | grep ^1_`" != "" ]
  then
    if   [ "`echo $dataset | grep +Run202[2-5]`" != "" ] 
    then
      echo auto:run3_data_prompt
      return
    fi
  elif [  "`echo $cmssw | grep ^1[56]_`" != "" ]
  then
    if   [ "`echo $dataset | grep +Run202[2-6]`" != "" ] 
    then
      echo auto:run3_data_prompt
      return
    fi
  elif [  "`echo $cmssw | grep ^14_`" != "" ]
  then
    if   [ "`echo $dataset | grep +Run202[234]`" != "" ] 
    then
      echo 140X_dataRun3_Prompt_v4
      return
    fi
  elif [  "`echo $cmssw | grep ^12_`" != "" ]
  then
    if   [ "`echo $dataset | grep +Run2016`" != "" ] || [ "`echo $dataset | grep +Run2017`" != "" ] || [ "`echo $dataset | grep +Run2018`" != "" ] 
    then
      echo auto:run2_data
      return
    fi
  else
    if   [ "`echo $dataset | grep MiniAODv2XXXXXX`" != "" ] ## ?? this was weird ?
    then
      echo auto:phase1_2018_realistic
      return
    else
      if  [ "`echo $dataset | grep +Run2022`" != "" ]
      then
        echo 130X_dataRun3_v2
        return
      elif  [ "`echo $dataset | grep +Run2023`" != "" ]
      then
        echo 130X_dataRun3_PromptAnalysis_v1
        return
      elif  [ "`echo $dataset | grep +Run2024`" != "" ]
      then
        echo 150X_dataRun3_v2
        return
      fi
    fi
  fi
  
  if   [ "`echo $dataset | grep +Run2016`" != "" ]
  then
    if [ "`echo $dataset | grep UL2016`" != "" ]
    then
      echo 106X_dataRun2_v35
      return
    else	
      echo 102X_dataRun2_v12
      return
    fi
  elif [ "`echo $dataset | grep +Run2017`" != "" ]
  then
    if   [ "`echo $dataset | grep 09Aug2019_UL2017`" != "" ]
    then
      echo 106X_dataRun2_v20
      return
    elif [ "`echo $dataset | grep UL2017`" != "" ]
    then
      echo 106X_dataRun2_v35
      return
    else
      echo 102X_dataRun2_v12
      return
    fi
  elif [ "`echo $dataset | grep +Run2018[A-C]`" != "" ]
  then
    if [ "`echo $dataset | grep UL2018`" != "" ]
    then
      echo 106X_dataRun2_v35
      return
    else
      echo 102X_dataRun2_v12
      return
    fi
  elif [ "`echo $dataset | grep +Run2018D`" != "" ]
  then
    if [ "`echo $dataset | grep UL2018`" != "" ]
    then
      echo 106X_dataRun2_v35
      return
    else
      echo 102X_dataRun2_Prompt_v15
      return
    fi
  elif  [ "`echo $dataset | grep +Run2022`" != "" ]
  then
    if [ "`echo $dataset | grep UL2018`" != "" ]
    then
      echo 124X_dataRun3_Prompt_v4
      return
    elif  [ "`echo $dataset | grep +Run2022[CDE]`" != "" ]
    then
      echo 130X_dataRun3_Prompt_v3
      return
    elif  [ "`echo $dataset | grep +Run2022[FG]`" != "" ]
    then
      echo 130X_dataRun3_PromptAnalysis_v1
      return
    else	
      echo 130X_dataRun3_v2
      return
    fi
  elif  [ "`echo $dataset | grep +Run2023[ABCD]`" != "" ]
  then
    echo 130X_dataRun3_PromptAnalysis_v1
    return
  else
    echo UNKNOWN
    return
  fi
}

function conditions_mc {
  # provide string for the conditions given a dataset to process
  dataset=`echo $1 |sed -e 's#^/##' -e 's#/#+#'`
  cmssw="$2"
  
  # 2026 low-pileup campaigns (nanodf/G00, CMSSW 16): matched by campaign, ahead of the release logic
  if   [ "`echo $dataset | grep +RunIII2026LowPUSummer26MiniAODv6`" != "" ]
  then
    echo 160X_mcRun3_2026_lowPU_v3
    return
  elif [ "`echo $dataset | grep +Run3Winter26MiniAODv6`" != "" ]
  then
    echo 150X_mcRun3_realistic_EOY25_forTSGStudies_v3
    return
  fi

  if   [  "`echo $cmssw | grep ^15_`" != "" ]
  then
    if   [ "`echo $dataset | grep +RunIII2024Summer24MiniAODv6`" != "" ]
    then
      echo auto:phase1_2024_realistic
      return
    elif [ "`echo $dataset | grep +RunIII2024Summer24MiniAOD`" != "" ]
    then
      echo auto:phase1_2024_realistic
      return
    elif [ "`echo $dataset | grep +Run3Summer23BPixMiniAODv4`" != "" ]
    then
      echo auto:phase1_2023_realistic_postBPix
      return
    elif [ "`echo $dataset | grep +Run3Summer23MiniAODv4`" != "" ]
    then
      echo auto:phase1_2023_realistic
      return
    elif [ "`echo $dataset | grep +Run3Summer22EEMiniAODv4`" != "" ]
    then
      echo auto:phase1_2022_realistic_postEE
      return
    elif [ "`echo $dataset | grep +Run3Summer22MiniAODv4`" != "" ]
    then
      echo auto:phase1_2022_realistic
      return
    elif [ "`echo $dataset | grep +Run3Summer22MiniAODv3`" != "" ]
    then
      echo auto:phase1_2022_realistic
      return
    elif [ "`echo $dataset | grep +RunIISummer20UL18MiniAODv2`" != "" ]
    then
      echo auto:phase1_2018_realistic
      return
    fi
  elif [  "`echo $cmssw | grep ^14_`" != "" ]
  then
    if   [ "`echo $dataset | grep +Run3Summer23BPixMiniAODv4`" != "" ]
    then
      echo auto:phase1_2023_realistic_postBPix
      return
    elif [ "`echo $dataset | grep +Run3Summer23MiniAODv4`" != "" ]
    then
      echo auto:phase1_2023_realistic
      return
    elif [ "`echo $dataset | grep +Run3Summer22EEMiniAODv4`" != "" ]
    then
      echo auto:phase1_2022_realistic_postEE
      return
    elif [ "`echo $dataset | grep +Run3Summer22MiniAODv4`" != "" ]
    then
      echo auto:phase1_2022_realistic
      return
    elif [ "`echo $dataset | grep +Run3Summer22EEMiniAODv3`" != "" ]
    then
      echo auto:phase1_2022_realistic_postEE
      return
    elif [ "`echo $dataset | grep +Run3Summer22MiniAODv3`" != "" ]
    then
      echo auto:phase1_2022_realistic
      return
    elif [ "`echo $dataset | grep +RunIISummer20UL18MiniAODv2`" != "" ]
    then
      echo auto:phase1_2018_realistic
      return
    fi
  elif [  "`echo $cmssw | grep ^12_`" != "" ]
  then
    if [ "`echo $dataset | grep +RunIISummer..UL18....AOD`" != "" ]
    then
      echo auto:phase1_2018_realistic
      return
    fi
  else
    if   [ "`echo $dataset | grep MiniAODv2XXXXXX`" != "" ] ## ?? this was weird ?
    then
      echo auto:phase1_2018_realistic
      return
    fi
  fi

  if   [ "`echo $dataset | grep +RunIISummer..UL16....AODAPV`" != "" ]
  then
    echo 106X_mcRun2_asymptotic_preVFP_v11
    return
  elif [ "`echo $dataset | grep +RunIISummer..UL16....AOD`" != "" ]
  then
    echo 106X_mcRun2_asymptotic_v17
    return
  elif [ "`echo $dataset | grep +RunIISummer..UL17....AOD`" != "" ]
  then
    echo 106X_mc2017_realistic_v9
    return
  elif [ "`echo $dataset | grep +RunIISummer..UL18....AOD`" != "" ]
  then
    echo 106X_upgrade2018_realistic_v16_L1v1
    return
  elif [ "`echo $dataset | grep +RunIISummer16`" != "" ]
  then
    if [ "`echo $dataset | grep MiniAODv2`" != "" ]
    then
      echo 94X_mcRun2_asymptotic_v2
      return
    else
      echo 102X_mcRun2_asymptotic_v7
      return
    fi
  elif [ "`echo $dataset | grep +RunIIFall17`" != "" ]
  then
    echo 102X_mc2017_realistic_v7
    return
  elif [ "`echo $dataset | grep +RunIIAutumn18`" != "" ]
  then
    echo 102X_upgrade2018_realistic_v20
  elif [ "`echo $dataset | grep SUEP`" != "" ]
  then
    echo 102X_upgrade2018_realistic_v20
    return
  elif  [ "`echo $dataset | grep +Run3Summer22EE`" != "" ]
  then
    echo 130X_mcRun3_2022_realistic_postEE_v6
    return
  elif  [ "`echo $dataset | grep +Run3Summer22`" != "" ]
  then
    echo 130X_mcRun3_2022_realistic_v5
    return
  elif [ "`echo $dataset | grep +Run3Summer23BPixMiniAODv4`" != "" ]
  then
    echo 130X_mcRun3_2023_realistic_postBPix_v2
  elif [ "`echo $dataset | grep +Run3Summer23MiniAODv4`" != "" ]
  then
    echo 130X_mcRun3_2023_realistic_v14
  elif [ "`echo $dataset | grep +Run3Summer23`" != "" ]
  then
    echo 130X_mcRun3_2023_realistic_v14
  elif [ "`echo $dataset | grep +RunIII2024Summer`" != "" ]
  then
    echo 150X_mcRun3_2024_realistic_v2
    #echo 150X_mcRun3_2024_realistic
  else
    echo UNKNOWN
    return
  fi
}

function showAds {
  echo ""
  echo " ============================================================================ "
  echo " Job ads in $PWD/.job.ad"
  cat $PWD/.job.ad | sort -u
  echo ""
  echo " ============================================================================ "
  echo " Machine ads in $PWD/.machine.ad"
  cat $PWD/.machine.ad | sort -u
  echo ""
  echo " ============================================================================ "
  echo ""
  echo " ============================================================================ "
  echo " Which singularity?"
  which singularity
}

function exeCmd {
  # provide a small frame for each command, also allows further steering
  echo " Executing: $*"
  $*
}  

function executeCmd {
  # provide a nice frame for each command, also allows further steering

  echo " "
  echo " =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-="
  exeCmd $*
  echo " Completed: $*"
  echo " =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-="
  echo " "
  
}  

function configureSite {
  # in case we are not at a CMS site we need to have a configuration
  #
  # -- ATTENTION -- CMSSW has to be setup before calling configure site
  #

  # get the certificates
  echo "---- Setup certificates ----"
  #CERTS_DIR="/etc/grid-security/certificates"
  CERTS_DIR="/cvmfs/cms.cern.ch/grid/etc/grid-security/certificates"
  if ! [ -d "$CERTS_DIR" ] 
  then
    CERTS_DIR="/cvmfs/oasis.opensciencegrid.org/osg-software/osg-wn-client/3.2/current/el6-x86_64/etc/grid-security/certificates"
    echo "Using OSG location at: $CERTS_DIR"
  else
    echo "Using CMS certificates: $CERTS_DIR"
  fi
  export X509_CERT_DIR=$CERTS_DIR
  export X509_USER_PROXY=`echo $BASEDIR/x509up_*`
  env | grep X509

  link="/cvmfs/cms.cern.ch/SITECONF/local"
  if ! [ -e "$link" ]                          # recover other setups
  then
    echo " Link does not exist: $link."
    echo " - try IN2P3: /etc/cvmfs/SITECONF/T1_VO_CMS_SW_DIR/SITECONF/local"
    link="/etc/cvmfs/SITECONF/T1_VO_CMS_SW_DIR/SITECONF/local"
    if ! [ -e "$link" ]                       # recover other setups
    then
      echo " ERROR  -- config does not exist locally"
    fi
  fi
  xml="$link/JobConfig/site-local-config.xml"

  echo "---- Setup SiteConfig ----"
  echo " Link       = $link"
  echo " Xml        = $xml"
  echo " CMSSW_BASE = $CMSSW_BASE"

  if [ -e "$xml" ]
  then
    echo " Config exists: $xml."
    return
  else
    echo " ERROR -- config does not exist: $xml"
  fi

  ls -lh $CMSSW_BASE/tgz/siteconf.tgz
  echo "  -- unpacking private local config to recover"
  executeCmd tar fzx $CMSSW_BASE/tgz/siteconf.tgz
  cd SITECONF
  rm -f local
  testGeoId=`curl -s http://cmsopsquid.cern.ch/wpad.dat | grep 'Bad Request'`
  if [ "$testGeoId" == "" ]
  then
    ln -s ./T3_US_OSG ./local
  else
    ln -s ./T2_US_MIT ./local
  fi

  ls -lhrt
  cd -
  # make sure this is the config to be used
  export CMS_PATH=`pwd`
}

function saveOutputFiles {
  # find all output files and copy them to the Tier-2
  gpack="$1"
  for file in `echo ${gpack}*`
  do
    saveOutputFile ${file}
  done
}  

function saveOutputFile {
  # find all output files and copy them to the Tier-2
  file="$1"
  pwd=`pwd`
    
  # define base output location
  #REMOTE_SERVER="se01.cmsaf.mit.edu"
  REMOTE_SERVER="t2dsk0011.cmsaf.mit.edu"
  REMOTE_BASE="/cms/store"
  REMOTE_USER_DIR="/user/paus/$CONFIG/$VERSION"
  REMOTE_SERVER_XRD="t2dsk0011.cmsaf.mit.edu"
  REMOTE_BASE_XRD="/store"

  # upload under a temporary '_copy' name and rename to the final '_tmp' name only once the copy is
  # complete, so the cataloging (checkFile) never sees a partially transferred file
  if [ "${file%_tmp.root}" != "${file}" ]
  then
    copy="${file%_tmp.root}_copy.root"
  else
    copy="${file}_copy"
  fi
  XRD_DIR="${REMOTE_BASE_XRD}${REMOTE_USER_DIR}/${TASK}/${TMP_PREFIX}"
  GSI_DIR="${REMOTE_BASE}${REMOTE_USER_DIR}/${TASK}/${TMP_PREFIX}"

  # copy with XRDCP first
  echo " Xrootd:\
  xrdcp -f file:///$pwd/${file} root://$REMOTE_SERVER_XRD/${XRD_DIR}/${copy}"
  xrdcp -f file:///$pwd/${file} root://$REMOTE_SERVER_XRD/${XRD_DIR}/${copy}
  rcXrdcp=$?
  echo " Xrdcp: $file"
  echo " RC:    $rcXrdcp"
  if [ ".$rcXrdcp" == ".0" ]
  then
    echo " Rename:\
  xrdfs $REMOTE_SERVER_XRD mv ${XRD_DIR}/${copy} ${XRD_DIR}/${file}"
    xrdfs $REMOTE_SERVER_XRD mv ${XRD_DIR}/${copy} ${XRD_DIR}/${file}
    rcRename=$?
    echo " Rename RC: $rcRename"
    if [ ".$rcRename" != ".0" ]
    then
      # the copy is complete: keep it, checkFile renames '_copy' files once they are old enough
      echo " WARNING - rename failed, complete copy left as: ${XRD_DIR}/${copy}"
    fi
  fi
  if [ ".$rcXrdcp" != ".0" ]
  then
    which gfal-copy
    echo " \
    gfal-copy -f -p file:///$pwd/${file} gsiftp://$REMOTE_SERVER:2811/${GSI_DIR}/${copy}"
    gfal-copy -f -p file:///$pwd/${file} gsiftp://$REMOTE_SERVER:2811/${GSI_DIR}/${copy}
    rcGfalcp=$?
    echo " Copying: $file"
    echo " Copy RC: $rcGfalcp"
    if [ ".$rcGfalcp" == ".0" ]
    then
      echo " \
    gfal-rename gsiftp://$REMOTE_SERVER:2811/${GSI_DIR}/${copy} gsiftp://$REMOTE_SERVER:2811/${GSI_DIR}/${file}"
      gfal-rename gsiftp://$REMOTE_SERVER:2811/${GSI_DIR}/${copy} \
                  gsiftp://$REMOTE_SERVER:2811/${GSI_DIR}/${file}
      rcGfalcp=$?
      echo " Rename RC: $rcGfalcp"
    fi
    if [ ".$rcGfalcp" != ".0" ]
    then
      echo " ERROR - second copy failed."
    else
      echo " DONE second try with success."
    fi
  else
    echo " DONE first try with success."
  fi

## 
## # this is somewhat overkill but works very reliably, I suppose
##  echo " Which gfal-copy are we using? \
##  which gfal-copy"
##  which gfal-copy
##  # now do the copy
##  echo "\
##  gfal-copy -p file:///$pwd/${file} \
##          gsiftp://$REMOTE_SERVER:2811/${REMOTE_BASE}${REMOTE_USER_DIR}/${TASK}/${TMP_PREFIX}/${file}"
##  gfal-copy -p file:///$pwd/${file} \
##          gsiftp://$REMOTE_SERVER:2811/${REMOTE_BASE}${REMOTE_USER_DIR}/${TASK}/${TMP_PREFIX}/${file}
##  rcCmsCp=$?
##  echo " Copying: $file"
##  echo " Copy RC: $rcCmsCp"
##  if [ ".$rcCmsCp" != ".0" ]
##  then
##    # removing remainders
##    echo "Remove file remainders:\
##    gfal-rm gsiftp://$REMOTE_SERVER:2811/${REMOTE_BASE}${REMOTE_USER_DIR}/${TASK}/${TMP_PREFIX}/${file}"
##    gfal-rm gsiftp://$REMOTE_SERVER:2811/${REMOTE_BASE}${REMOTE_USER_DIR}/${TASK}/${TMP_PREFIX}/${file}
##    rcSrmRm=$?
##    echo " Remove RC: $rcSrmRm"
##    # now do the backup copy using xrootd
##    echo " Try again:\
##    xrdcp file:///$pwd/${file} \
##          root://$REMOTE_SERVER_XRD/${REMOTE_BASE_XRD}${REMOTE_USER_DIR}/${TASK}/${TMP_PREFIX}/${file}"
##    xrdcp file:///$pwd/${file} \
##          root://$REMOTE_SERVER_XRD/${REMOTE_BASE_XRD}${REMOTE_USER_DIR}/${TASK}/${TMP_PREFIX}/${file}
##    rcCmsCp=$?
##    echo " ReCopying: $file"
##    echo " ReCopy RC: $rcCmsCp"
##  fi
}

function downloadFiles {
  # find all input files and loop through to 

  # read command line parameters
  task="$1"
  gpack="$2"
  lfn="$3"

  echo " "
  echo " Downloading all input files: $task $gpack $lfn"
  echo " ============================"
  #cat $BASEDIR/$task.lfns

  # grep the input files belonging to this job
  echo " INPUTS:  grep $gpack $BASEDIR/$task.lfns | cut -d' ' -f2"
  if [ ${#gpack} == "36" ]
  then
    inputLfns=`grep $gpack $BASEDIR/$task.lfns | cut -d' ' -f2`
  elif [ ${#gpack} == "4" ]
  then
    inputLfns=`grep ^$gpack $BASEDIR/$task.lfns | cut -d' ' -f2`
  else
    inputLfns=`grep $gpack.root $BASEDIR/$task.lfns | cut -d' ' -f2`
  #else
  #  echo " ERROR -- unexpected GPACK: $gpack"
  #  echo " END -- "`date +%s`
  #  exit 253
  fi
  echo " Input LFNs: $inputLfns"
  echo " "
  echo " VOMS-PROXY-INFO "
  voms-proxy-info -all
  cd $WORKDIR; pwd; ls -lhrt

  rm -rf ./inputFiles
  touch  ./inputFiles

  for lfn in $inputLfns
  do
    fileId=`basename $lfn | sed 's/.root//'`
    downloadFile $fileId $lfn
    if ! [ -e "./$fileId.root" ]
    then
      echo " EXIT(255) -- download failed."
      echo " END -- "`date +%s`
      exit 255
    fi

    # add this file to the input list
    echo " GPACK #gpack: ${#gpack} "
    if   [ ${#gpack} == "4" ]
    then
      echo "$fileId.root" >> ./inputFiles
    elif [ ${#gpack} == "36" ]
    then
      echo "file:$fileId.root" >> ./inputFiles
    fi
  done

  echo " =========================="
  echo "  Input files for this job "
  echo " =========================="
  cat ./inputFiles
}

function downloadFile {
  # download one given lfn using xrootd

  # read command line parameters
  gpack="$1"
  lfn="$2"

  if [ -e "$lfn" ]; then
    echo " File exists locally: $lfn"
    ln -s $lfn
  fi

  # setting server list and showing certificate
  serverList="cmsxrootd.fnal.gov cms-xrd-global.cern.ch xrootd.unl.edu"
  #serverList="cms-xrd-global.cern.ch"
  voms-proxy-info -all

  # in case this is private MIT Tier-2 data
  if [ "`echo $lfn | grep store/user/paus`" != "" ]
  then
    serverList="t2dsk0011.cmsaf.mit.edu xrootd.cmsaf.mit.edu xrootd1.cmsaf.mit.edu xrootd10.cmsaf.mit.edu "
  fi

  echo ""
  echo " Make local copy of the root file with LFN: $lfn"

  if [ -e "./$gpack.root" ]
  then
    echo " File exists already locally: ./$gpack.root"
  else
    for server in $serverList
    do
      echo " Trying server: $server at "`date`
      echo " Execute:  xrdcp -s root://$server/$lfn ./$gpack.root"
      which xrdcp
      xrdcp -s root://$server/$lfn ./$gpack.root
      rc="$?"
  
      if [ "$rc" != "0" ]
      then
        echo " ERROR -- Copy command failed (potential leftovers deleted) -- RC: $rc at "`date`
        rm -f ./$gpack.root
      fi
  
      if [ -e "./$gpack.root" ]
      then
        echo " Looks like copy worked on server: $server at "`date`
        break
      else
        echo " ERROR -- ./$gpack.root does not exist or corrupt (RC:$rc, server:$server at "`date`")"
      fi
    done
  fi

  if [ -e "./$gpack.root" ]
  then
    ls -lhrt ./$gpack.root
  else
    echo " ERROR -- input file ./$gpack.root does not exist. Failed on all servers: $serverList"
    echo "          EXIT now because there is no AOD* file to process."
    return
  fi
}  

function iniState {
  # provide a short summary of where we are when we start the job

  h=`basename $0`
  echo "Script:    $h"
  echo "Arguments: $*"
  
  # some basic printing
  echo " "
  echo "${h}: Show who and where we are"
  echo " start time    : "`date`
  echo " user executing: "`id`
  echo " running on    : "`hostname`
  echo " uname -a      : "`uname -a`
  echo " executing in  : "`pwd`
  echo " submitted from: $SUBMIT_HOSTNAME"
  echo ""
}  

function initialState {
  # provide a summary of where we are when we start the job

  iniState $*
  echo ""
  echo " HOME:" ~/
  echo " "
  cat /proc/cpuinfo | grep -i flags | sort -u
  #env | sort -u
  ls -lhrta
  showDiskSpace
}

function haveCvmfs {
  # check whether we have CVMFS available on the node

  echo ""
  echo " Checking CVMFS "
  echo " ============== "
  source /cvmfs/cms.cern.ch/cmsset_default.sh
  if [ ".$?" == ".0" ]
  then
    echo " -> cvmfs found: /cvmfs/cms.cern.ch/cmsset_default.sh"
  else
    echo " ERROR : cvmfs not found: ls -lhrt /"
    ls -lhrt /
    ls -lhrt /cvmfs
    df /cvmfs
    echo ""
    echo " CVMFS ads - job"
    grep -i cvmfs $PWD/.job.ad
    echo ""
    echo " CVMFS ads - machine"
    grep -i cvmfs $PWD/.machine.ad
    echo ""
    return 252
  fi
}

function setupCmssw {
  # setup a specific CMSSW release and add the local python path
  # - this will use the present working directory to do this

  THIS_CMSSW_VERSION="$1"
  PWD=`pwd`
  echo ""
  echo "============================================================"
  echo " Initialize CMSSW $THIS_CMSSW_VERSION"
  # this is the best way to do it but el8 builds are not on Tier3
  #SCRAM_ARCH=`grep CMSSW_$THIS_CMSSW_VERSION /cvmfs/cms.cern.ch/releases.map|grep prodarch=1|cut -d \; -f1|sed 's/architecture=//'`
  # not perfect but will avoid not having the right release
  SCRAM_ARCH=`tar fzt $BASEDIR/kraken_$THIS_CMSSW_VERSION.tgz | grep ^lib/| cut -d / -f2|tail -1`
  echo " -- SCRAM_ARCH: $SCRAM_ARCH"
  scram project CMSSW CMSSW_$THIS_CMSSW_VERSION
  pwd
  ls -lhrt
  ls -lhrt CMSSW_$THIS_CMSSW_VERSION/lib
  cd CMSSW_$THIS_CMSSW_VERSION/src 
  echo " setting CMSSW environment"
  eval `scram runtime -sh`

  if [ -e  "$BASEDIR/kraken_$THIS_CMSSW_VERSION.tgz" ]
  then
    cd ..
    tar fzx $BASEDIR/kraken_$THIS_CMSSW_VERSION.tgz
    rm      $BASEDIR/kraken_$THIS_CMSSW_VERSION.tgz  # cleanup is good
  fi

  if [ -d "$WORKDIR/CMSSW_$THIS_CMSSW_VERSION/src/Bmm5" ] 
  then
    echo " -- SCRAM: setup - rabit, xgboost"
    ## is needed for SL6 ?!
    ##export LD_PRELOAD=$CMSSW_BASE/external/$SCRAM_ARCH/lib/libxgboost.so
    cd $WORKDIR/CMSSW_$THIS_CMSSW_VERSION/src
    scram setup Bmm5/NanoAOD/external-tools/rabit.xml
    scram setup Bmm5/NanoAOD/external-tools/xgboost.xml
    cd -
  fi

  cd $PWD
  echo "============================================================"
  configureSite
  echo ""
}

function showDiskSpace {
  # implement a simple minded summary of the available disk space and usage

  [ -z $BASEDIR ] && $BASEDIR="./"

  echo ""
  echo " Disk space overview "
  echo " =================== "
  df -h $BASEDIR
  echo ""
  echo " Disk space usage "
  echo " ================ "
  du -sh $BASEDIR/*
}

function testBatch {
  # implement simple minded/not perfect test to see whether script is run in batch

  batch=0
  if [ ".`echo $BASEDIR | grep $USER`" == "." ]
  then
    batch=1
  fi
  return $batch
}

#---------------------------------------------------------------------------------------------------
# Progress reporting: while cmsRun runs, publish the number of events processed so far into the
# job ad (KrakenEventsDone, KrakenEventsTime) through the chirp connection to the shadow. Needs
# "+WantIOProxy = True" in the submit file. Read by trackJobs.py (condor_q/condor_history).
#---------------------------------------------------------------------------------------------------
function chirpAttrs {
  # usage: chirpAttrs <attr> <value> [<attr> <value> ...]   (values are ClassAd expressions)
  local chirp=`command -v condor_chirp 2> /dev/null`
  if [ ".$chirp" == "." ] && [ -n "$CONDOR_CONFIG" ] && command -v condor_config_val > /dev/null 2>&1
  then
    chirp="`condor_config_val LIBEXEC 2> /dev/null`/condor_chirp"
  fi
  if [ -x "$chirp" ]
  then
    while [ $# -ge 2 ]
    do
      $chirp set_job_attr "$1" "$2" || return 1
      shift 2
    done
    return 0
  fi
  # no condor_chirp in reach (container): speak the chirp protocol ourselves
  python3 - "$@" <<'PYEOF'
import os,sys,socket
from urllib.parse import quote
cfg = os.environ.get('_CONDOR_CHIRP_CONFIG') or \
      os.path.join(os.environ.get('_CONDOR_SCRATCH_DIR',os.environ.get('BASEDIR','.')),'.chirp.config')
host,port,cookie = open(cfg).read().split()[:3]
f = socket.create_connection((host,int(port)),timeout=30).makefile('rw')
def cmd(c):
    f.write(c + '\n'); f.flush()
    rc = int(f.readline().strip() or -1)
    if rc < 0:
        sys.exit('chirp: %s failed (%d)'%(c.split()[0],rc))
cmd('cookie ' + cookie)
a = sys.argv[1:]
for i in range(0,len(a)-1,2):
    cmd('set_job_attr %s %s'%(quote(a[i]),quote(a[i+1])))
PYEOF
}

function reportProgress {
  # loop: every KRAKEN_PROGRESS_EVERY seconds (default 300) take the last cmsRun record number
  local every=${KRAKEN_PROGRESS_EVERY:-300}
  local stderr=${1:-$BASEDIR/_condor_stderr}
  local n last=""
  while sleep $every
  do
    n=`tail -c 20000 $stderr 2> /dev/null | grep -o 'Begin processing the [0-9]*' | tail -1 | awk '{print $4}'`
    if [ -n "$n" ] && [ "$n" != "$last" ]
    then
      chirpAttrs KrakenEventsDone $n KrakenEventsTime `date +%s` 2>&1 | head -1
      last=$n
    fi
  done
}

function startProgress {
  # start the reporter in the background, remember its pid
  if [ "$KRAKEN_PROGRESS_EVERY" == "0" ]
  then
    return
  fi
  if ! chirpAttrs KrakenEventsDone 0 KrakenEventsTime `date +%s`
  then
    echo " WARNING - chirp not working, no progress reporting"
    return
  fi
  echo " INFO - progress reporting via chirp every ${KRAKEN_PROGRESS_EVERY:-300} s"
  reportProgress "$@" &
  PROGRESS_PID=$!
}

function stopProgress {
  # stop the reporter and publish the final count
  if [ -n "$PROGRESS_PID" ]
  then
    kill $PROGRESS_PID 2> /dev/null
    wait $PROGRESS_PID 2> /dev/null
    PROGRESS_PID=""
    local stderr=${1:-$BASEDIR/_condor_stderr}
    local n=`tail -c 20000 $stderr 2> /dev/null | grep -o 'Begin processing the [0-9]*' | tail -1 | awk '{print $4}'`
    [ -n "$n" ] && chirpAttrs KrakenEventsDone $n KrakenEventsTime `date +%s` > /dev/null 2>&1
  fi
}
